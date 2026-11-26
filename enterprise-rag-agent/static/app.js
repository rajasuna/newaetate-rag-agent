// State & Elements
const chatForm = document.getElementById('chat-form');
const userInput = document.getElementById('user-input');
const chatMessages = document.getElementById('chat-messages');
const toolTraces = document.getElementById('tool-traces');
const ragCitations = document.getElementById('rag-citations');
const ordersList = document.getElementById('orders-list');
const kbList = document.getElementById('kb-list');
const ticketsList = document.getElementById('tickets-list');

// Tabs
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.add('hidden'));

        btn.classList.add('active');
        const tabId = `tab-${btn.dataset.tab}`;
        document.getElementById(tabId).classList.remove('hidden');
    });
});

// Load Enterprise Data
async function loadEnterpriseContext() {
    try {
        // 1. Orders
        const ordersRes = await fetch('/api/orders');
        const ordersData = await ordersRes.json();
        ordersList.innerHTML = ordersData.orders.map(o => `
            <div class="data-card" onclick="sendQuickPrompt('What is the status of ${o.order_id}?')">
                <div class="data-card-title">
                    <span>${o.order_id}</span>
                    <span class="status-pill ${o.status}">${o.status}</span>
                </div>
                <div class="data-card-meta">
                    <strong>${o.product_name}</strong><br>
                    Customer: ${o.customer_name}<br>
                    Date: ${o.order_date} | ₹${o.amount_inr.toLocaleString('en-IN')}
                </div>
            </div>
        `).join('');

        // 2. Knowledge Base
        const kbRes = await fetch('/api/knowledge-base');
        const kbData = await kbRes.json();
        kbList.innerHTML = kbData.chunks.map(c => `
            <div class="data-card">
                <div class="data-card-title">
                    <span>${c.title}</span>
                </div>
                <div class="data-card-meta">
                    Source: <code>${c.source}</code><br>
                    ${c.content_preview}
                </div>
            </div>
        `).join('');

        // 3. Tickets
        loadTickets();
    } catch (err) {
        console.error("Error loading enterprise context:", err);
    }
}

async function loadTickets() {
    try {
        const ticketsRes = await fetch('/api/tickets');
        const ticketsData = await ticketsRes.json();
        if (ticketsData.tickets.length === 0) {
            ticketsList.innerHTML = '<div class="empty-trace">No escalated tickets in queue.</div>';
            return;
        }
        ticketsList.innerHTML = ticketsData.tickets.map(t => `
            <div class="data-card">
                <div class="data-card-title">
                    <span>${t.ticket_id}</span>
                    <span class="status-pill ${t.status}">${t.priority}</span>
                </div>
                <div class="data-card-meta">
                    Order: ${t.order_id || 'N/A'}<br>
                    Summary: ${t.summary}<br>
                    <small>${t.created_at}</small>
                </div>
            </div>
        `).join('');
    } catch (e) {
        console.error("Error fetching tickets:", e);
    }
}

// Markdown formatting helper
function formatMarkdown(text) {
    let html = text
        .replace(/### (.*?)\n/g, '<h3>$1</h3>')
        .replace(/## (.*?)\n/g, '<h2>$1</h2>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/`(.*?)`/g, '<code>$1</code>')
        .replace(/\n- (.*?)(?=\n|$)/g, '<li>$1</li>');

    // Wrap li elements in ul
    html = html.replace(/(<li>.*?<\/li>)/gs, '<ul>$1</ul>');
    html = html.replace(/\n\n/g, '<br><br>');
    return html;
}

// Handle Chat Submission
async function executeQuery(queryText) {
    if (!queryText.trim()) return;

    // Add User Message
    const userMsgEl = document.createElement('div');
    userMsgEl.className = 'message user';
    userMsgEl.innerHTML = `
        <div class="msg-avatar">👤</div>
        <div class="msg-body">${queryText}</div>
    `;
    chatMessages.appendChild(userMsgEl);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    // Loading indicator for assistant
    const assistantMsgEl = document.createElement('div');
    assistantMsgEl.className = 'message assistant';
    assistantMsgEl.innerHTML = `
        <div class="msg-avatar">🤖</div>
        <div class="msg-body">
            <span style="color: var(--text-secondary);">Analyzing intent, querying database & RAG index...</span>
        </div>
    `;
    chatMessages.appendChild(assistantMsgEl);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: queryText })
        });
        const data = await response.json();

        // Render response
        assistantMsgEl.querySelector('.msg-body').innerHTML = formatMarkdown(data.response);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        // Render Tool Traces
        renderTraces(data.traces);

        // Render Citations
        renderCitations(data.citations);

        // Reload tickets in case a new ticket was created
        loadTickets();
    } catch (err) {
        assistantMsgEl.querySelector('.msg-body').innerHTML = `<span style="color: var(--danger);">System error communicating with FDE Agent API.</span>`;
    }
}

function renderTraces(traces) {
    if (!traces || traces.length === 0) {
        toolTraces.innerHTML = '<div class="empty-trace">No tools invoked for this query.</div>';
        return;
    }

    toolTraces.innerHTML = traces.map(t => `
        <div class="trace-item">
            <div class="trace-tool">
                <span>⚡ ${t.tool}</span>
                <span class="status-pill ${t.status.toUpperCase()}">${t.status}</span>
            </div>
            <div class="trace-detail">
<strong>Input:</strong> ${JSON.stringify(t.input, null, 2)}
<strong>Output:</strong> ${JSON.stringify(t.output, null, 2)}
            </div>
        </div>
    `).join('');
}

function renderCitations(citations) {
    if (!citations || citations.length === 0) {
        ragCitations.innerHTML = '<div class="empty-trace">No knowledge base citations triggered.</div>';
        return;
    }

    ragCitations.innerHTML = citations.map(c => `
        <div class="citation-card">
            <div class="citation-header">
                <span>📄 ${c.title}</span>
                <span class="citation-score">Match: ${Math.round(c.relevance * 100)}%</span>
            </div>
            <div class="citation-snippet">
                <strong>File:</strong> <code>${c.source}</code><br>
                ${c.snippet}
            </div>
        </div>
    `).join('');
}

function sendQuickPrompt(promptText) {
    userInput.value = promptText;
    executeQuery(promptText);
    userInput.value = '';
}

chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const q = userInput.value;
    userInput.value = '';
    executeQuery(q);
});

// Initialize on page load
loadEnterpriseContext();
