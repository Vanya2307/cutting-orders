const catalog = document.querySelector('#decor-catalog');
const decorList = document.querySelector('#decor-list');
const rowTemplate = document.querySelector('#decor-row-template');
const decorEmpty = document.querySelector('#decor-empty');
const decorCount = document.querySelector('#decor-count');
const pagination = document.querySelector('#decor-pagination');
const prevItem = document.querySelector('#decor-prev-item');
const nextItem = document.querySelector('#decor-next-item');
const pageLabel = document.querySelector('#decor-page');
const prevButton = document.querySelector('#decor-prev');
const nextButton = document.querySelector('#decor-next');
const searchForm = document.querySelector('#decor-search-form');
const searchInput = document.querySelector('#decor-search');
const filterButtons = document.querySelectorAll('[data-filter]');

const apiUrl = catalog.dataset.apiUrl;
const materialType = catalog.dataset.materialType;


const filters = {
    manufacturer: '',
    hasGrain: '',
    search: '',
    page: 1,
};

function buildUrl() {
    const params = new URLSearchParams();
    params.append('material_type', materialType);

    if (filters.manufacturer) {
        params.append('manufacturer', filters.manufacturer);
    }

    if (filters.hasGrain) {
        params.append('has_grain', filters.hasGrain);
    }

    if (filters.search) {
        params.append('search', filters.search);
    }

    params.append('page', filters.page);
    return `${apiUrl}?${params}`;

}


async function loadDecors() {
    const response = await fetch(buildUrl());
    const data = await response.json();
    
    decorList.replaceChildren();

    for (const material of data.results) {
        const row = rowTemplate.content.cloneNode(true);

        row.querySelector('.decor-row').href = material.detail_url;
        row.querySelector('.decor-code').textContent = material.decor_code;
        row.querySelector('.decor-name').textContent = material.decor_name;
        row.querySelector('.decor-manufacturer').textContent = material.manufacturer;
        row.querySelector('.decor-size').textContent = `${Number(material.thickness)} мм · ${material.board_length} × ${material.board_width} мм`;

        let grainText = 'Без фладер';
        if (material.has_grain) {
            row.querySelector('.decor-row').classList.add('has-grain');
            grainText = 'С фладер';
        }
        row.querySelector('.decor-grain-text').textContent = grainText;
        decorList.append(row);
    }
    decorEmpty.hidden = data.count > 0;

    const totalPages = Math.ceil(data.count / 20);

    decorCount.textContent = `Намерени: ${data.count}`;
    pagination.hidden = totalPages <= 1;
    prevItem.hidden = !data.previous;
    nextItem.hidden = !data.next;
    pageLabel.textContent = `Страница ${filters.page} от ${totalPages}`;
}

function goBack() {
    filters.page -= 1;
    loadDecors();
}

function goForward() {
    filters.page += 1;
    loadDecors();
}

prevButton.addEventListener('click', goBack);
nextButton.addEventListener('click', goForward);

function searchDecors(event) {
    event.preventDefault();
    filters.search = searchInput.value.trim();
    filters.page = 1;
    loadDecors();
}

searchForm.addEventListener('submit', searchDecors);

function chooseFilter(event) {
    const button = event.currentTarget;
    const name = button.dataset.filter;

    if (name === 'manufacturer') {
        filters.manufacturer = button.dataset.value;
    } else {
        filters.hasGrain = button.dataset.value;
    }

    filters.page = 1;

    for (const other of filterButtons) {
        if (other.dataset.filter === name) {
            const isSelected = other === button;
            other.classList.toggle('btn-accent', isSelected);
            other.classList.toggle('btn-outline-accent', !isSelected);
        }
    }
    loadDecors();
}

for (const button of filterButtons) {
    button.addEventListener('click', chooseFilter);
}

loadDecors();