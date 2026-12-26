let allResources = [];
const selectedIndices = new Set();
let currentCategory = 'all';
let currentTaskId = null;
let eventSource = null;

const CATEGORY_LABELS = {
    document: '文档',
    video: '视频',
    audio: '音频',
    image: '图片',
    archive: '压缩包',
    other: '其他',
};

function toggleCookieSection() {
    const inputs = document.getElementById('cookieInputs');
    const icon = document.getElementById('cookieToggleIcon');
    if (inputs.style.display === 'none') {
        inputs.style.display = 'block';
        icon.textContent = '▲';
    } else {
        inputs.style.display = 'none';
        icon.textContent = '▼';
    }
}

function getCookies() {
    const cookies = {};
    const sessdata = document.getElementById('sessdataInput').value.trim();
    if (sessdata) cookies.SESSDATA = sessdata;
    const xhsCookie = document.getElementById('xhsCookieInput').value.trim();
    if (xhsCookie) {
        if (xhsCookie.includes('=')) {
            xhsCookie.split(';').forEach(part => {
                const eq = part.indexOf('=');
                if (eq > 0) {
                    const key = part.substring(0, eq).trim();
                    const val = part.substring(eq + 1).trim();
                    if (key && val) cookies[key] = val;
                }
            });
        } else {
            cookies.a1 = xhsCookie;
        }
    }
    const weiboCookie = document.getElementById('weiboCookieInput').value.trim();
    if (weiboCookie) {
        if (weiboCookie.includes('=')) {
            weiboCookie.split(';').forEach(part => {
                const eq = part.indexOf('=');
                if (eq > 0) {
                    const key = part.substring(0, eq).trim();
                    const val = part.substring(eq + 1).trim();
                    if (key && val) cookies['weibo_' + key] = val;
                }
            });
        } else {
            cookies.weibo_SUB = weiboCookie;
        }
    }
    const zhihuCookie = document.getElementById('zhihuCookieInput').value.trim();
    if (zhihuCookie) {
        if (zhihuCookie.includes('=')) {
            zhihuCookie.split(';').forEach(part => {
                const eq = part.indexOf('=');
                if (eq > 0) {
                    const key = part.substring(0, eq).trim();
                    const val = part.substring(eq + 1).trim();
                    if (key && val) cookies['zhihu_' + key] = val;
                }
            });
        } else {
            cookies.zhihu_cookie = zhihuCookie;
        }
    }
    const douyinCookie = document.getElementById('douyinCookieInput').value.trim();
    if (douyinCookie) {
        if (douyinCookie.includes('=')) {
            douyinCookie.split(';').forEach(part => {
                const eq = part.indexOf('=');
                if (eq > 0) {
                    const key = part.substring(0, eq).trim();
                    const val = part.substring(eq + 1).trim();
                    if (key && val) cookies['douyin_' + key] = val;
                }
            });
        } else {
            cookies.douyin_cookie = douyinCookie;
        }
    }
    const pixivCookie = document.getElementById('pixivCookieInput').value.trim();
    if (pixivCookie) {
        if (pixivCookie.includes('=')) {
            pixivCookie.split(';').forEach(part => {
                const eq = part.indexOf('=');
                if (eq > 0) {
                    const key = part.substring(0, eq).trim();
                    const val = part.substring(eq + 1).trim();
                    if (key && val) cookies['pixiv_' + key] = val;
                }
            });
        } else {
            cookies.pixiv_PHPSESSID = pixivCookie;
        }
    }
    const twitterCookie = document.getElementById('twitterCookieInput').value.trim();
    if (twitterCookie) {
        if (twitterCookie.includes('=')) {
            twitterCookie.split(';').forEach(part => {
                const eq = part.indexOf('=');
                if (eq > 0) {
                    const key = part.substring(0, eq).trim();
                    const val = part.substring(eq + 1).trim();
                    if (key && val) cookies['twitter_' + key] = val;
                }
            });
        } else {
            cookies.twitter_auth_token = twitterCookie;
        }
    }
    const instagramCookie = document.getElementById('instagramCookieInput').value.trim();
    if (instagramCookie) {
        if (instagramCookie.includes('=')) {
            instagramCookie.split(';').forEach(part => {
                const eq = part.indexOf('=');
                if (eq > 0) {
                    const key = part.substring(0, eq).trim();
                    const val = part.substring(eq + 1).trim();
                    if (key && val) cookies['instagram_' + key] = val;
                }
            });
        } else {
            cookies.instagram_sessionid = instagramCookie;
        }
    }
    const pinterestCookie = document.getElementById('pinterestCookieInput').value.trim();
    if (pinterestCookie) {
        if (pinterestCookie.includes('=')) {
            pinterestCookie.split(';').forEach(part => {
                const eq = part.indexOf('=');
                if (eq > 0) {
                    const key = part.substring(0, eq).trim();
                    const val = part.substring(eq + 1).trim();
                    if (key && val) cookies['pinterest_' + key] = val;
                }
            });
        } else {
            cookies.pinterest_cookie = pinterestCookie;
        }
    }
    const tiebaCookie = document.getElementById('tiebaCookieInput').value.trim();
    if (tiebaCookie) {
        if (tiebaCookie.includes('=')) {
            tiebaCookie.split(';').forEach(part => {
                const eq = part.indexOf('=');
                if (eq > 0) {
                    const key = part.substring(0, eq).trim();
                    const val = part.substring(eq + 1).trim();
                    if (key && val) cookies['tieba_' + key] = val;
                }
            });
        } else {
            cookies.tieba_BDUSS = tiebaCookie;
        }
    }
    return cookies;
}

function analyzeUrl() {
    const urlInput = document.getElementById('urlInput');
    const url = urlInput.value.trim();
    if (!url) {
        showToast('请输入网址', 'error');
        return;
    }

    const btn = document.getElementById('analyzeBtn');
    const btnText = btn.querySelector('.btn-text');
    const btnLoading = btn.querySelector('.btn-loading');
    btn.disabled = true;
    btnText.style.display = 'none';
    btnLoading.style.display = 'inline';

    fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: url, cookies: getCookies() }),
    })
    .then(resp => resp.json())
    .then(data => {
        if (data.error) {
            showToast(data.error, 'error');
            return;
        }

        allResources = data.resources || [];
        selectedIndices.clear();
        const resultSection = document.getElementById('resultSection');
        resultSection.style.display = 'block';

        document.getElementById('pageTitle').textContent = data.page_title || '未命名页面';
        document.getElementById('pageUrl').textContent = data.final_url || url;

        updateCategoryCounts();
        filterByCategory('all', document.querySelector('.tab[data-category="all"]'));
        showToast(`发现 ${allResources.length} 个资源`, 'success');
    })
    .catch(err => {
        showToast('请求失败: ' + err.message, 'error');
    })
    .finally(() => {
        btn.disabled = false;
        btnText.style.display = 'inline';
        btnLoading.style.display = 'none';
    });
}

function updateCategoryCounts() {
    const counts = { all: 0, document: 0, video: 0, audio: 0, image: 0, archive: 0, other: 0 };
    allResources.forEach(r => {
        counts.all++;
        counts[r.category] = (counts[r.category] || 0) + 1;
    });

    document.getElementById('countAll').textContent = counts.all;
    document.getElementById('countDocument').textContent = counts.document;
    document.getElementById('countVideo').textContent = counts.video;
    document.getElementById('countAudio').textContent = counts.audio;
    document.getElementById('countImage').textContent = counts.image;
    document.getElementById('countArchive').textContent = counts.archive;
    document.getElementById('countOther').textContent = counts.other;
}

function filterByCategory(category, btn) {
    currentCategory = category;
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    if (btn) btn.classList.add('active');
    renderResources();
}

function renderResources() {
    const tbody = document.getElementById('resourceTableBody');
    const emptyState = document.getElementById('emptyState');
    const resourceList = document.querySelector('.resource-list');

    tbody.innerHTML = allResources.map((r, idx) => {
        if (currentCategory !== 'all' && r.category !== currentCategory) return '';
        const hasHeaders = r.headers ? '<span class="special-badge" title="需要特殊请求头下载">🔐</span>' : '';
        const dashNote = r.name.includes('视频流') ? '<span class="dash-note" title="DASH视频流仅含画面无声音，需配合音频流使用ffmpeg合并">⚠</span>' : '';
        return `
        <tr>
            <td><input type="checkbox" class="resource-checkbox" data-index="${idx}"
                aria-label="选择第 ${idx + 1} 项" ${selectedIndices.has(idx) ? 'checked' : ''}
                onchange="setRowSelected(this); updateSelectedCount()"></td>
            <td class="resource-name">${hasHeaders}${dashNote}${escapeHtml(r.name)}</td>
            <td><span class="category-badge ${r.category}">${CATEGORY_LABELS[r.category] || r.category}</span></td>
            <td><span class="extension-tag">${escapeHtml(r.extension || '—')}</span></td>
            <td><a class="resource-url" href="${escapeHtml(r.url)}" target="_blank" title="${escapeHtml(r.url)}">${escapeHtml(truncateUrl(r.url, 45))}</a></td>
        </tr>
        `;
    }).join('');

    const empty = tbody.rows.length === 0;
    resourceList.style.display = empty ? 'none' : 'block';
    emptyState.style.display = empty ? 'block' : 'none';
    updateSelectedCount();
}

function setRowSelected(cb) {
    const index = Number(cb.dataset.index);
    if (cb.checked) selectedIndices.add(index);
    else selectedIndices.delete(index);
}

function toggleSelectAll() {
    const checked = document.getElementById('selectAll').checked;
    document.querySelectorAll('.resource-checkbox').forEach(cb => {
        cb.checked = checked;
        setRowSelected(cb);
    });
    updateSelectedCount();
}

function clearSelection() {
    selectedIndices.clear();
    document.querySelectorAll('.resource-checkbox').forEach(cb => {
        cb.checked = false;
    });
    updateSelectedCount();
}

function updateSelectedCount() {
    const count = selectedIndices.size;
    const visible = document.querySelectorAll('.resource-checkbox').length;
    const checked = document.querySelectorAll('.resource-checkbox:checked').length;
    const hidden = count - checked;
    document.getElementById('selectedCount').textContent =
        `共选 ${count} 项` + (hidden ? `（其他分类 ${hidden} 项）` : '');
    document.getElementById('clearSelection').disabled = count === 0;
    const download = document.getElementById('downloadBtn');
    download.disabled = count === 0 || download.ariaBusy === 'true';

    const selectAll = document.getElementById('selectAll');
    selectAll.disabled = visible === 0;
    selectAll.checked = visible > 0 && checked === visible;
    selectAll.indeterminate = checked > 0 && checked < visible;
}

function getSelectedResources() {
    return allResources.filter((_, index) => selectedIndices.has(index)).map(({ url, name, headers }) =>
        headers ? { url, name, headers } : { url, name }
    );
}

function setDownloadBusy(busy) {
    document.getElementById('downloadBtn').ariaBusy = String(busy);
    if (!busy && currentTaskId) {
        const reconnect = document.getElementById('reconnectBtn');
        reconnect.disabled = false;
        reconnect.textContent = '重新连接进度';
    }
    updateSelectedCount();
}

function startDownload() {
    const selected = getSelectedResources();
    if (selected.length === 0) {
        showToast('请至少选择一个资源', 'error');
        return;
    }

    if (currentTaskId) {
        if (!confirm('原任务状态未知，新建任务可能导致重复下载。仍要开始新任务吗？')) return;
        eventSource?.close();
        eventSource = null;
        document.getElementById('reconnectBtn').disabled = true;
    }
    setDownloadBusy(true);

    fetch('/api/download', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resources: selected, save_dir: '' }),
    })
    .then(resp => resp.json())
    .then(data => {
        if (data.error) {
            showToast(data.error, 'error');
            setDownloadBusy(false);
            return;
        }
        showProgressSection(selected.length);
        listenProgress(data.task_id);
    })
    .catch(err => {
        showToast('下载请求失败: ' + err.message, 'error');
        setDownloadBusy(false);
    });
}

function showProgressSection(total) {
    const section = document.getElementById('progressSection');
    section.style.display = 'block';
    document.getElementById('progressRecovery').hidden = true;
    document.getElementById('progressBar').style.width = '0%';
    document.getElementById('progressText').textContent = `0 / ${total}`;
    document.getElementById('progressPercent').textContent = '0%';
    document.getElementById('successCount').textContent = '0';
    document.getElementById('failedCount').textContent = '0';
    document.getElementById('currentFile').textContent = '';
    document.getElementById('cancelDownloadBtn').disabled = false;
    document.getElementById('cancelDownloadBtn').style.display = 'inline-block';
    section.scrollIntoView({ behavior: 'smooth' });
}

function listenProgress(taskId) {
    currentTaskId = taskId;
    const recovery = document.getElementById('progressRecovery');
    const reconnect = document.getElementById('reconnectBtn');
    if (eventSource) eventSource.close();
    reconnect.disabled = true;
    reconnect.textContent = '正在连接进度…';
    eventSource = new EventSource(`/api/download/progress?task_id=${taskId}`);

    eventSource.onmessage = function(event) {
        if (this !== eventSource) return;
        const data = JSON.parse(event.data);
        if (!recovery.hidden) {
            recovery.hidden = true;
            setDownloadBusy(true);
        }

        const cancelled = data.status === 'cancelled';
        if (cancelled || data.status === 'done') {
            eventSource.close();
            eventSource = null;
            currentTaskId = null;

            const total = data.total || 0;
            const completed = data.completed_count || 0;
            const failed = data.failed_count || 0;
            const pct = total > 0 ? Math.round(((completed + failed) / total) * 100) : 100;

            document.getElementById('progressBar').style.width = pct + '%';
            document.getElementById('progressText').textContent = `${completed + failed} / ${total}`;
            document.getElementById('progressPercent').textContent = pct + '%';
            document.getElementById('successCount').textContent = completed;
            document.getElementById('failedCount').textContent = failed;
            const message = data.message || (cancelled ? '下载已取消' : '下载完成');
            document.getElementById('currentFile').textContent = message;
            document.getElementById('cancelDownloadBtn').style.display = 'none';
            setDownloadBusy(false);

            showToast(message, data.task_error ? 'error' : cancelled || failed > 0 ? 'info' : 'success');
            return;
        }

        const total = data.total || 1;
        const current = data.current || 0;
        const pct = Math.round((current / total) * 100);

        document.getElementById('progressBar').style.width = pct + '%';
        document.getElementById('progressText').textContent = `${current} / ${total}`;
        document.getElementById('progressPercent').textContent = pct + '%';
        document.getElementById('successCount').textContent = data.completed_count || 0;
        document.getElementById('failedCount').textContent = data.failed_count || 0;

        if (data.filename) {
            document.getElementById('currentFile').textContent = '正在下载: ' + data.filename;
        }
    };

    eventSource.onerror = function() {
        if (this !== eventSource) return;
        eventSource.close();
        eventSource = null;
        document.getElementById('currentFile').textContent = '';
        recovery.hidden = false;
        setDownloadBusy(false);
    };
}

async function cancelDownload() {
    const taskId = currentTaskId;
    const button = document.getElementById('cancelDownloadBtn');
    if (!taskId || button.disabled) return;

    button.disabled = true;
    try {
        const response = await fetch('/api/download/cancel', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ task_id: taskId }),
        });
        if (!response.ok) throw new Error('HTTP ' + response.status);
        if (taskId === currentTaskId) showToast('正在取消下载...', 'info');
    } catch (err) {
        if (taskId !== currentTaskId) return;
        button.disabled = false;
        showToast('取消请求失败: ' + err.message, 'error');
    }
}

function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

function truncateUrl(url, maxLen) {
    if (!url || url.length <= maxLen) return url || '';
    return url.substring(0, maxLen) + '...';
}

function showToast(message, type) {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${type || 'info'}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
        if (toast.parentNode) {
            toast.parentNode.removeChild(toast);
        }
    }, 3000);
}

document.getElementById('urlInput').addEventListener('keydown', function(e) {
    if (e.key === 'Enter') {
        analyzeUrl();
    }
});
