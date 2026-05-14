// ===== FLASH MESSAGES AUTO-DISMISS =====
document.addEventListener('DOMContentLoaded', function () {
    const flashes = document.querySelectorAll('.flash');
    flashes.forEach(function (flash, i) {
        setTimeout(function () {
            flash.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
            flash.style.opacity = '0';
            flash.style.transform = 'translateX(100%)';
            setTimeout(function () { flash.remove(); }, 400);
        }, 3000 + i * 500);
    });
});

// ===== MODAL HELPERS =====
function openModal(id) {
    var el = document.getElementById(id);
    if (el) el.classList.add('active');
}
function closeModal(id) {
    var el = document.getElementById(id);
    if (el) el.classList.remove('active');
}
// Close modal on overlay click
document.addEventListener('click', function (e) {
    if (e.target.classList.contains('modal-overlay')) {
        e.target.classList.remove('active');
    }
});
// Close modal on Escape
document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
        document.querySelectorAll('.modal-overlay.active').forEach(function (m) {
            m.classList.remove('active');
        });
    }
});

// ===== DONUT CHART =====
function drawDonut(canvas, data, colors) {
    var ctx = canvas.getContext('2d');
    var total = data.reduce(function (a, b) { return a + b; }, 0);
    if (total === 0) {
        // Draw empty state
        ctx.beginPath();
        ctx.arc(140, 140, 100, 0, Math.PI * 2);
        ctx.strokeStyle = 'rgba(255,255,255,0.1)';
        ctx.lineWidth = 30;
        ctx.stroke();
        ctx.fillStyle = '#64748b';
        ctx.font = '14px Inter, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('No tasks', 140, 145);
        return;
    }
    var startAngle = -Math.PI / 2;
    for (var i = 0; i < data.length; i++) {
        var slice = (data[i] / total) * Math.PI * 2;
        ctx.beginPath();
        ctx.arc(140, 140, 100, startAngle, startAngle + slice);
        ctx.strokeStyle = colors[i];
        ctx.lineWidth = 30;
        ctx.lineCap = 'butt';
        ctx.stroke();
        startAngle += slice;
    }
    // Center text
    ctx.fillStyle = '#f1f5f9';
    ctx.font = 'bold 28px Inter, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(total, 140, 134);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '12px Inter, sans-serif';
    ctx.fillText('Total Tasks', 140, 156);
}

// ===== KANBAN DRAG & DROP =====
function initKanbanDragDrop(csrfToken) {
    var cards = document.querySelectorAll('.task-card[draggable="true"]');
    var columns = document.querySelectorAll('.kanban-cards');

    cards.forEach(function (card) {
        card.addEventListener('dragstart', function (e) {
            e.dataTransfer.setData('text/plain', card.dataset.taskId);
            card.classList.add('dragging');
        });
        card.addEventListener('dragend', function () {
            card.classList.remove('dragging');
        });
    });

    columns.forEach(function (col) {
        col.addEventListener('dragover', function (e) {
            e.preventDefault();
            col.style.background = 'rgba(99, 102, 241, 0.05)';
        });
        col.addEventListener('dragleave', function () {
            col.style.background = '';
        });
        col.addEventListener('drop', function (e) {
            e.preventDefault();
            col.style.background = '';
            var taskId = e.dataTransfer.getData('text/plain');
            var newStatus = col.dataset.status;
            var taskCard = document.getElementById('task-' + taskId);

            if (taskCard && taskCard.parentElement !== col) {
                col.appendChild(taskCard);
                updateTaskStatus(taskId, newStatus, csrfToken);
                updateColumnCounts();
            }
        });
    });
}

function updateTaskStatus(taskId, status, csrfToken) {
    fetch('/tasks/' + taskId + '/status', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken
        },
        body: JSON.stringify({ status: status })
    })
    .then(function (res) { return res.json(); })
    .then(function (data) {
        if (!data.success) {
            showToast('Failed to update task status', 'danger');
        }
    })
    .catch(function () {
        showToast('Network error', 'danger');
    });
}

function updateColumnCounts() {
    document.querySelectorAll('.kanban-column').forEach(function (col) {
        var count = col.querySelector('.kanban-cards').children.length;
        col.querySelector('.kanban-count').textContent = count;
    });
}

// ===== TOAST NOTIFICATIONS =====
function showToast(message, type) {
    type = type || 'info';
    var container = document.getElementById('flashMessages');
    if (!container) {
        container = document.createElement('div');
        container.className = 'flash-messages';
        container.id = 'flashMessages';
        document.body.appendChild(container);
    }
    var toast = document.createElement('div');
    toast.className = 'flash flash-' + type;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(function () {
        toast.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(100%)';
        setTimeout(function () { toast.remove(); }, 400);
    }, 3000);
}

// ===== SIDEBAR RESPONSIVE =====
document.addEventListener('click', function (e) {
    var sidebar = document.getElementById('sidebar');
    var toggle = document.getElementById('menuToggle');
    if (sidebar && toggle && window.innerWidth <= 768) {
        if (!sidebar.contains(e.target) && !toggle.contains(e.target)) {
            sidebar.classList.remove('open');
        }
    }
});
