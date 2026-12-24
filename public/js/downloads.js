function formatBytes(bytes) {
  if (!bytes || bytes < 1024) return `${bytes || 0} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export class DownloadsModal {
  constructor(catalog) {
    this.catalog = catalog;
    this.activeTab = 'cards';
    this.selectedCards = new Set();
    this.selectedLayers = new Set();
    this.searchQuery = '';

    this.backdrop = document.getElementById('downloads-modal');
    this.container = document.getElementById('modal-list-container');
    this.searchInput = document.getElementById('modal-search');
    this.summaryEl = document.getElementById('modal-selection-summary');
    this.downloadBtn = document.getElementById('modal-download-btn');

    this.bindEvents();
    this.updateCounts();
  }

  updateCounts() {
    document.getElementById('tab-cards-count').textContent = this.catalog?.totalCards ?? 0;
    document.getElementById('tab-layers-count').textContent = this.catalog?.totalLayers ?? 0;
  }

  open(tab = 'cards') {
    this.activeTab = tab;
    this.backdrop.hidden = false;
    this.updateTabsUI();
    this.renderList();
    this.searchInput.focus();
  }

  close() {
    this.backdrop.hidden = true;
  }

  updateTabsUI() {
    document.querySelectorAll('.modal-tab').forEach((btn) => {
      const isActive = btn.dataset.tab === this.activeTab;
      btn.classList.toggle('is-active', isActive);
      btn.setAttribute('aria-selected', String(isActive));
    });
  }

  renderList() {
    const q = this.searchQuery.trim().toLowerCase();
    this.container.innerHTML = '';

    if (this.activeTab === 'cards') {
      const groups = new Map();
      for (const card of this.catalog.cards || []) {
        if (q && !card.title.toLowerCase().includes(q) && !card.axisTitle.toLowerCase().includes(q) && !card.id.toLowerCase().includes(q)) {
          continue;
        }
        const key = `${card.axisNumber} · ${card.axisTitle}`;
        if (!groups.has(key)) groups.set(key, []);
        groups.get(key).push(card);
      }

      if (groups.size === 0) {
        this.container.innerHTML = '<p class="mono-small">No se encontraron tarjetas con ese filtro.</p>';
        return;
      }

      for (const [groupName, items] of groups.entries()) {
        const sec = document.createElement('div');
        sec.innerHTML = `<p class="modal-group-title">${groupName}</p>`;
        items.forEach((card) => {
          const row = document.createElement('div');
          row.className = 'modal-item';
          const checked = this.selectedCards.has(card.id);
          row.innerHTML = `
            <label class="modal-item-left">
              <input type="checkbox" data-card-id="${card.id}" ${checked ? 'checked' : ''} />
              <span><strong>${card.id}</strong> · ${card.title}</span>
            </label>
            <span class="modal-item-meta">${card.format} · ${formatBytes(card.sizeBytes)}</span>
          `;
          row.querySelector('input').addEventListener('change', (e) => {
            if (e.target.checked) this.selectedCards.add(card.id);
            else this.selectedCards.delete(card.id);
            this.updateSelectionSummary();
          });
          sec.appendChild(row);
        });
        this.container.appendChild(sec);
      }
    } else {
      const layers = (this.catalog.layers || []).filter(
        (l) => !q || l.name.toLowerCase().includes(q) || l.category.toLowerCase().includes(q)
      );
      if (layers.length === 0) {
        this.container.innerHTML = '<p class="mono-small">No se encontraron capas con ese filtro.</p>';
        return;
      }
      layers.forEach((layer) => {
        const row = document.createElement('div');
        row.className = 'modal-item';
        const checked = this.selectedLayers.has(layer.id);
        row.innerHTML = `
          <label class="modal-item-left">
            <input type="checkbox" data-layer-id="${layer.id}" ${checked ? 'checked' : ''} />
            <span><strong>${layer.name}</strong> <small class="mono-small">(${layer.features} elementos)</small></span>
          </label>
          <span class="modal-item-meta">${layer.format} · ${formatBytes(layer.sizeBytes)}</span>
        `;
        row.querySelector('input').addEventListener('change', (e) => {
          if (e.target.checked) this.selectedLayers.add(layer.id);
          else this.selectedLayers.delete(layer.id);
          this.updateSelectionSummary();
        });
        this.container.appendChild(row);
      });
    }

    this.updateSelectionSummary();
  }

  updateSelectionSummary() {
    const total = this.selectedCards.size + this.selectedLayers.size;
    this.summaryEl.textContent = `${total} elemento${total === 1 ? '' : 's'} seleccionado${total === 1 ? '' : 's'} (${this.selectedCards.size} tarjetas, ${this.selectedLayers.size} capas)`;
    this.downloadBtn.disabled = total === 0;
  }

  bindEvents() {
    document.getElementById('close-dl-modal').addEventListener('click', () => this.close());
    this.backdrop.addEventListener('click', (e) => {
      if (e.target === this.backdrop) this.close();
    });

    document.querySelectorAll('.modal-tab').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.activeTab = btn.dataset.tab;
        this.updateTabsUI();
        this.renderList();
      });
    });

    this.searchInput.addEventListener('input', () => {
      this.searchQuery = this.searchInput.value;
      this.renderList();
    });

    document.getElementById('modal-select-all').addEventListener('click', () => {
      if (this.activeTab === 'cards') {
        (this.catalog.cards || []).forEach((c) => this.selectedCards.add(c.id));
      } else {
        (this.catalog.layers || []).forEach((l) => this.selectedLayers.add(l.id));
      }
      this.renderList();
    });

    document.getElementById('modal-clear-all').addEventListener('click', () => {
      if (this.activeTab === 'cards') this.selectedCards.clear();
      else this.selectedLayers.clear();
      this.renderList();
    });

    this.downloadBtn.addEventListener('click', () => {
      const params = new URLSearchParams();
      params.set('type', 'custom');
      if (this.selectedCards.size) params.set('cards', [...this.selectedCards].join(','));
      if (this.selectedLayers.size) params.set('layers', [...this.selectedLayers].join(','));
      window.location.href = `/api/download/bundle?${params.toString()}`;
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !this.backdrop.hidden) this.close();
    });
  }
}
