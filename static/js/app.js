document.addEventListener('DOMContentLoaded', function () {
  var toggle = document.getElementById('menuToggle');
  var nav = document.getElementById('mainNav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      closeHeaderSearch();
      var isOpen = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(isOpen));
      toggle.setAttribute('aria-label', isOpen ? 'بستن منو' : 'باز کردن منو');
    });
    nav.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () {
        nav.classList.remove('open');
        toggle.setAttribute('aria-expanded', 'false');
        toggle.setAttribute('aria-label', 'باز کردن منو');
      });
    });
  }

  var userMenu = document.getElementById('userMenu');
  var userBtn = document.getElementById('userMenuBtn');
  if (userMenu && userBtn) {
    userBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      var isOpen = userMenu.classList.toggle('open');
      userBtn.setAttribute('aria-expanded', String(isOpen));
      userMenu.querySelector('.user-dropdown').setAttribute('aria-hidden', String(!isOpen));
    });
    document.addEventListener('click', function (e) {
      if (!userMenu.contains(e.target)) {
        userMenu.classList.remove('open');
        userBtn.setAttribute('aria-expanded', 'false');
        userMenu.querySelector('.user-dropdown').setAttribute('aria-hidden', 'true');
      }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        userMenu.classList.remove('open');
        userBtn.setAttribute('aria-expanded', 'false');
        userMenu.querySelector('.user-dropdown').setAttribute('aria-hidden', 'true');
        userBtn.focus();
      }
    });
  }

  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (nav && toggle) {
      nav.classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
      toggle.setAttribute('aria-label', 'باز کردن منو');
    }
    if (searchForm && searchForm.classList.contains('open')) closeHeaderSearch();
  });

  var searchForm = document.getElementById('headerSearch');
  var searchInput = document.getElementById('headerSearchInput');
  var searchClear = document.getElementById('searchClear');
  var searchToggle = document.getElementById('searchToggle');

  function closeHeaderSearch() {
    if (!searchForm) return;
    searchForm.classList.remove('open');
    if (searchToggle) {
      searchToggle.setAttribute('aria-expanded', 'false');
      searchToggle.setAttribute('aria-label', 'باز کردن جستجو');
    }
  }

  function openHeaderSearch() {
    if (!searchForm) return;
    searchForm.classList.add('open');
    if (searchToggle) {
      searchToggle.setAttribute('aria-expanded', 'true');
      searchToggle.setAttribute('aria-label', 'بستن جستجو');
    }
    if (nav && toggle && nav.classList.contains('open')) {
      nav.classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
      toggle.setAttribute('aria-label', 'باز کردن منو');
    }
    window.setTimeout(function () { searchInput.focus(); }, 40);
  }

  if (searchForm && searchInput) {
    function syncSearchClear() {
      if (searchClear) searchClear.classList.toggle('is-hidden', !searchInput.value);
    }
    syncSearchClear();
    searchInput.addEventListener('input', syncSearchClear);
    if (searchClear) {
      searchClear.addEventListener('click', function () {
        searchInput.value = '';
        syncSearchClear();
        searchInput.focus();
      });
    }
    if (searchToggle) {
      searchToggle.addEventListener('click', function (e) {
        e.stopPropagation();
        if (searchForm.classList.contains('open')) {
          closeHeaderSearch();
        } else {
          openHeaderSearch();
        }
      });
    }
    var mobileSearchBtn = document.getElementById('mobileSearchBtn');
    if (mobileSearchBtn) {
      mobileSearchBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        if (searchForm.classList.contains('open')) {
          closeHeaderSearch();
        } else {
          openHeaderSearch();
        }
        searchInput.focus();
      });
    }
    document.addEventListener('click', function (e) {
      if (!searchForm.classList.contains('open')) return;
      if (searchForm.contains(e.target) || (searchToggle && searchToggle.contains(e.target))) return;
      closeHeaderSearch();
    });
    document.addEventListener('keydown', function (e) {
      var tag = (document.activeElement && document.activeElement.tagName) || '';
      var typing = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT'
        || (document.activeElement && document.activeElement.isContentEditable);
      if (e.key === '/' && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) {
        e.preventDefault();
        if (searchToggle && window.getComputedStyle(searchToggle).display !== 'none') {
          openHeaderSearch();
        } else {
          searchInput.focus();
          searchInput.select();
        }
      } else if (e.key === 'Escape' && document.activeElement === searchInput) {
        if (searchInput.value) {
          searchInput.value = '';
          syncSearchClear();
        } else {
          closeHeaderSearch();
          searchInput.blur();
        }
      }
    });
  }

  document.querySelectorAll('[data-tab-group]').forEach(function (group) {
    var buttons = Array.prototype.slice.call(group.querySelectorAll('.panel-tab-btn[data-tab-target]'));
    if (!buttons.length) return;
    var param = group.getAttribute('data-tab-param') || 'tab';

    function targetsOf(btn) {
      return btn.getAttribute('data-tab-target').split(/\s+/).map(function (id) {
        return document.getElementById(id);
      }).filter(Boolean);
    }
    function tabIdOf(btn) {
      return btn.getAttribute('data-tab-id') || btn.getAttribute('data-tab-target').split(/\s+/)[0];
    }
    function activate(btn, updateUrl) {
      buttons.forEach(function (other) {
        var active = other === btn;
        other.classList.toggle('active', active);
        other.setAttribute('aria-selected', String(active));
        other.setAttribute('tabindex', active ? '0' : '-1');
        targetsOf(other).forEach(function (panel) { panel.hidden = !active; });
      });
      if (updateUrl && window.history && window.history.replaceState) {
        var url = new URL(window.location.href);
        url.searchParams.set(param, tabIdOf(btn));
        window.history.replaceState(null, '', url.pathname + url.search);
      }
      group.dispatchEvent(new CustomEvent('tabchange', { detail: { id: tabIdOf(btn), button: btn } }));
    }
    var requested = new URLSearchParams(window.location.search).get(param);
    var initial = buttons.filter(function (btn) { return tabIdOf(btn) === requested; })[0] || buttons[0];
    activate(initial, false);

    buttons.forEach(function (btn, index) {
      btn.addEventListener('click', function () { activate(btn, true); });
      btn.addEventListener('keydown', function (e) {
        if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight' && e.key !== 'Home' && e.key !== 'End') return;
        e.preventDefault();
        var next = index;
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
          next = (index + (e.key === 'ArrowLeft' ? 1 : buttons.length - 1)) % buttons.length;
        }
        if (e.key === 'Home') next = 0;
        if (e.key === 'End') next = buttons.length - 1;
        buttons[next].focus();
        activate(buttons[next], true);
      });
    });
  });

  var contentTabs = document.querySelectorAll('[data-content-tab]');
  var contentPanels = document.querySelectorAll('[data-content-panel]');
  var contentCurrent = document.getElementById('contentCurrent');
  var contentEditor = document.getElementById('contentEditor');
  var contentSidebarToggle = document.getElementById('contentSidebarToggle');
  function activateContentTab(tab) {
    var target = tab.getAttribute('data-content-tab');
    contentTabs.forEach(function (item) {
      var active = item === tab;
      item.classList.toggle('active', active);
      item.setAttribute('aria-selected', String(active));
      item.setAttribute('tabindex', active ? '0' : '-1');
    });
    contentPanels.forEach(function (panel) {
      var active = panel.getAttribute('data-content-panel') === target;
      panel.classList.toggle('active', active);
      panel.hidden = !active;
    });
    if (contentCurrent) {
      contentCurrent.textContent = tab.getAttribute('data-title') || tab.textContent.trim();
    }
    if (contentEditor && window.matchMedia('(max-width: 992px)').matches) {
      contentEditor.classList.add('sidebar-collapsed');
      if (contentSidebarToggle) contentSidebarToggle.setAttribute('aria-expanded', 'false');
    }
  }
  if (contentSidebarToggle && contentEditor) {
    contentSidebarToggle.addEventListener('click', function () {
      var collapsed = contentEditor.classList.toggle('sidebar-collapsed');
      contentSidebarToggle.setAttribute('aria-expanded', String(!collapsed));
    });
  }
  contentTabs.forEach(function (tab, index) {
    tab.addEventListener('click', function () { activateContentTab(tab); });
    tab.addEventListener('keydown', function (e) {
      if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown' && e.key !== 'Home' && e.key !== 'End') return;
      e.preventDefault();
      var nextIndex = index;
      if (e.key === 'ArrowDown') nextIndex = (index + 1) % contentTabs.length;
      if (e.key === 'ArrowUp') nextIndex = (index - 1 + contentTabs.length) % contentTabs.length;
      if (e.key === 'Home') nextIndex = 0;
      if (e.key === 'End') nextIndex = contentTabs.length - 1;
      contentTabs[nextIndex].focus();
      activateContentTab(contentTabs[nextIndex]);
    });
  });

  document.querySelectorAll('[data-sortable]').forEach(function (list) {
    var orderUrl = list.getAttribute('data-order-url');
    var csrf = list.getAttribute('data-csrf') || '';
    var dragging = null;
    var touchItem = null;

    function saveOrder() {
      if (!orderUrl) return;
      var ids = Array.prototype.map.call(
        list.querySelectorAll('.sortable-item'),
        function (item) { return item.getAttribute('data-id'); }
      );
      list.classList.add('is-saving');
      fetch(orderUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrf,
          'X-Requested-With': 'XMLHttpRequest'
        },
        body: JSON.stringify({ order: ids })
      }).then(function (response) {
        if (!response.ok) throw new Error('save failed');
        list.classList.remove('is-saving');
        list.classList.add('is-saved');
        setTimeout(function () { list.classList.remove('is-saved'); }, 1500);
      }).catch(function () {
        list.classList.remove('is-saving');
        list.classList.add('is-error');
        setTimeout(function () { list.classList.remove('is-error'); }, 2500);
      });
    }

    function afterElement(y) {
      var candidates = Array.prototype.filter.call(
        list.querySelectorAll('.sortable-item:not(.dragging)'),
        function (item) { return item.getBoundingClientRect().top + item.offsetHeight / 2 > y; }
      );
      return candidates[0] || null;
    }

    list.addEventListener('dragstart', function (e) {
      var item = e.target.closest('.sortable-item');
      if (!item) return;
      dragging = item;
      item.classList.add('dragging');
      if (e.dataTransfer) {
        e.dataTransfer.effectAllowed = 'move';
        e.dataTransfer.setData('text/plain', item.getAttribute('data-id') || '');
      }
    });

    list.addEventListener('dragover', function (e) {
      if (!dragging) return;
      e.preventDefault();
      if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
      var after = afterElement(e.clientY);
      if (after) {
        if (after !== dragging.nextElementSibling) list.insertBefore(dragging, after);
      } else if (list.lastElementChild !== dragging) {
        list.appendChild(dragging);
      }
    });

    list.addEventListener('dragend', function () {
      if (!dragging) return;
      dragging.classList.remove('dragging');
      dragging = null;
      saveOrder();
    });

    list.addEventListener('touchstart', function (e) {
      var item = e.target.closest('.sortable-item');
      if (!item || e.target.closest('button, a, input, select, textarea')) return;
      touchItem = item;
      item.classList.add('dragging');
    }, { passive: true });

    list.addEventListener('touchmove', function (e) {
      if (!touchItem) return;
      e.preventDefault();
      var touch = e.touches[0];
      var after = afterElement(touch.clientY);
      if (after) {
        if (after !== touchItem.nextElementSibling) list.insertBefore(touchItem, after);
      } else if (list.lastElementChild !== touchItem) {
        list.appendChild(touchItem);
      }
    }, { passive: false });

    list.addEventListener('touchend', function () {
      if (!touchItem) return;
      touchItem.classList.remove('dragging');
      touchItem = null;
      saveOrder();
    });
  });

  var loading = document.getElementById('pageLoading');
  function showPageLoading() {
    if (!loading) return;
    loading.hidden = false;
    loading.setAttribute('aria-hidden', 'false');
    document.body.classList.add('is-page-loading');
  }
  function hidePageLoading() {
    if (!loading) return;
    loading.hidden = true;
    loading.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('is-page-loading');
  }
  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var link = e.target.closest('a[href]');
    if (!link) return;
    if (link.target && link.target !== '' && link.target !== '_self') return;
    var href = link.getAttribute('href') || '';
    if (!/\/read\//.test(href)) return;
    showPageLoading();
  });
  window.addEventListener('pageshow', hidePageLoading);

  var toasts = document.querySelectorAll('.toast');
  toasts.forEach(function (toast) {
    setTimeout(function () {
      toast.style.transition = 'opacity 0.4s';
      toast.style.opacity = '0';
      setTimeout(function () { toast.remove(); }, 400);
    }, 4000);
  });
});
