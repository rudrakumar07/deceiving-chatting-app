/**
 * Handles the main newspaper page.
 * Loads articles from the API and manages the 'secret' search keyword.
 */

document.addEventListener("DOMContentLoaded", () => {
    loadArticles();
    setupSearch();
});

async function loadArticles() {
    const container = document.getElementById("articles-grid");
    const featuredEl = document.getElementById("featured-article");

    try {
        const resp = await API.get("/api/v1/articles");
        if (!resp.ok) throw new Error("API error");
        
        const articles = await resp.json();
        if (!articles.length) return container.innerHTML = "<p>No news today.</p>";

        // Pick the first one for the top 'featured' slot
        const [featured, ...rest] = articles;
        renderFeatured(featured, featuredEl);
        
        // Put the rest in the grid
        container.innerHTML = rest.map(a => renderCard(a)).join("");
        
        // Make the cards clickable
        container.querySelectorAll(".article-card").forEach(card => 
            card.onclick = () => openArticle(card.dataset.id)
        );

    } catch (err) {
        container.innerHTML = "<p>Couldn't load the news grid.</p>";
    }
}

function renderFeatured(article, el) {
    el.innerHTML = `
        <h2>${escapeHtml(article.title)}</h2>
        <p class="subtitle">${escapeHtml(article.subtitle)}</p>
        <p class="meta">${escapeHtml(article.author)} | ${escapeHtml(article.date)}</p>
        <p class="summary">${escapeHtml(article.summary)}</p>
    `;
    el.onclick = () => openArticle(article.id);
    el.style.cursor = "pointer";
}

function renderCard(article) {
    return `
        <div class="article-card" data-id="${escapeHtml(article.id)}">
            <div class="category">${escapeHtml(article.category)}</div>
            <h3>${escapeHtml(article.title)}</h3>
            <p class="meta">${escapeHtml(article.author)} | ${escapeHtml(article.date)}</p>
            <p class="summary">${escapeHtml(article.summary)}</p>
        </div>
    `;
}

async function openArticle(id) {
    // Fetch the full content when they click a card
    const resp = await API.get(`/api/v1/articles/${id}`);
    if (resp.ok) showModal(await resp.json());
}

function showModal(article) {
    const overlay = document.createElement("div");
    overlay.className = "modal-overlay";
    overlay.innerHTML = `
        <div class="modal-content">
            <button class="close-btn">&times;</button>
            <h2>${escapeHtml(article.title)}</h2>
            <p class="subtitle">${escapeHtml(article.subtitle)}</p>
            <div class="content">${escapeHtml(article.content)}</div>
        </div>
    `;
    
    // Close when they click the 'X' or the background
    overlay.onclick = (e) => {
        if (e.target === overlay || e.target.classList.contains("close-btn")) overlay.remove();
    };
    document.body.appendChild(overlay);
}

function setupSearch() {
    const input = document.getElementById("search-input");
    const handleSearch = () => {
        const query = input.value.trim().toLowerCase();
        
        // The Backdoor: Secret keyword to access the login page
        if (query === "truth") {
            window.location.href = "login.html";
            return;
        }

        // Local filtering
        document.querySelectorAll(".article-card, #featured-article").forEach(el => {
            const matches = el.textContent.toLowerCase().includes(query);
            el.style.display = matches ? "" : "none";
        });
    };

    input.onkeydown = (e) => e.key === "Enter" && handleSearch();
    document.getElementById("search-btn").onclick = handleSearch;
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}
