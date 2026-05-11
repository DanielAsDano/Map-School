/**
 * MapSchool — Client-side JavaScript
 * Handles: polling, filters, confirm modals, flash messages, CSRF
 */
document.addEventListener('DOMContentLoaded', function () {

  // ─── CSRF Token for all fetch requests ──────────────────
  const csrfMeta = document.querySelector('meta[name="csrf-token"]');
  const csrfToken = csrfMeta ? csrfMeta.getAttribute('content') : '';

  function fetchWithCsrf(url, options = {}) {
    options.headers = options.headers || {};
    options.headers['X-CSRFToken'] = csrfToken;
    return fetch(url, options);
  }

  // ─── Flash message auto-dismiss ─────────────────────────
  document.querySelectorAll('.flash-container .alert').forEach(function (alert) {
    setTimeout(function () {
      alert.style.transition = 'opacity .4s ease, transform .4s ease';
      alert.style.opacity = '0';
      alert.style.transform = 'translateX(40px)';
      setTimeout(function () { alert.remove(); }, 400);
    }, 5000);
  });

  // ─── Sidebar toggle (mobile) ────────────────────────────
  var sidebarToggle = document.getElementById('sidebarToggle');
  var sidebar = document.getElementById('sidebar');
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener('click', function () {
      sidebar.classList.toggle('open');
    });
    document.addEventListener('click', function (e) {
      if (sidebar.classList.contains('open') &&
          !sidebar.contains(e.target) &&
          e.target !== sidebarToggle) {
        sidebar.classList.remove('open');
      }
    });
  }

  // ─── Confirm modal for destructive actions ──────────────
  var confirmModal = document.getElementById('confirmModal');
  if (confirmModal) {
    var bsModal = new bootstrap.Modal(confirmModal);
    var confirmForm = document.getElementById('confirmForm');
    var confirmMessage = document.getElementById('confirmMessage');

    document.querySelectorAll('[data-confirm]').forEach(function (btn) {
      btn.addEventListener('click', function (e) {
        e.preventDefault();
        var message = this.getAttribute('data-confirm') || 'Are you sure?';
        var action = this.getAttribute('data-action') || this.closest('form').action;
        confirmMessage.textContent = message;
        confirmForm.action = action;
        bsModal.show();
      });
    });
  }

  // ─── Spaces availability polling (every 60s) ───────────
  var spacesTable = document.getElementById('spacesTable');
  if (spacesTable) {
    function updateSpaceStatuses() {
      fetch('/api/spaces/status')
        .then(function (r) { return r.json(); })
        .then(function (data) {
          Object.keys(data).forEach(function (spaceId) {
            var badge = document.querySelector('[data-space-id="' + spaceId + '"]');
            if (badge) {
              var s = data[spaceId].status;
              badge.className = s === 'available' ? 'badge badge-available' : 'badge badge-occupied';
              badge.textContent = s === 'available' ? 'Available' : 'Occupied';
            }
          });
          // Remove skeletons
          document.querySelectorAll('.skeleton-badge').forEach(function (el) { el.remove(); });
        })
        .catch(function () { /* silently retry next interval */ });
    }
    updateSpaceStatuses();
    setInterval(updateSpaceStatuses, 60000);
  }

  // ─── Notices polling (every 120s) ───────────────────────
  var noticesFeed = document.getElementById('noticesFeed');
  if (noticesFeed) {
    function updateNotices() {
      fetch('/api/notices/active')
        .then(function (r) { return r.json(); })
        .then(function (notices) {
          var urgentHtml = '';
          var normalHtml = '';
          notices.forEach(function (n) {
            if (n.priority === 'urgent') {
              urgentHtml += '<div class="notice-banner" id="notice-' + n.id + '">' +
                '<div><strong><i class="bi bi-exclamation-triangle-fill me-2"></i>' + escapeHtml(n.title) + '</strong> — ' + escapeHtml(n.body.substring(0, 120)) + '</div>' +
                '<button type="button" class="btn-close" onclick="this.parentElement.remove()"></button></div>';
            } else {
              normalHtml += '<div class="card notice-card mb-3"><div class="card-body">' +
                '<div class="notice-title">' + escapeHtml(n.title) + '</div>' +
                '<div class="notice-meta"><i class="bi bi-person me-1"></i>' + escapeHtml(n.author) + ' · ' + n.created_at + '</div>' +
                '<div class="notice-body">' + escapeHtml(n.body) + '</div></div></div>';
            }
          });
          var urgentContainer = document.getElementById('urgentNotices');
          var normalContainer = document.getElementById('normalNotices');
          if (urgentContainer) urgentContainer.innerHTML = urgentHtml;
          if (normalContainer) normalContainer.innerHTML = normalHtml;
        })
        .catch(function () {});
    }
    setInterval(updateNotices, 120000);
  }

  // ─── Filter form auto-submit ────────────────────────────
  document.querySelectorAll('.filter-auto-submit').forEach(function (select) {
    select.addEventListener('change', function () {
      this.closest('form').submit();
    });
  });

  // ─── Utility: escape HTML ──────────────────────────────
  function escapeHtml(str) {
    var div = document.createElement('div');
    div.appendChild(document.createTextNode(str));
    return div.innerHTML;
  }
});
