(function() {
    const scriptTag = document.currentScript;
    const storeKey = scriptTag.getAttribute('data-store');
    
    if (!storeKey) {
        console.error("ShopAssist: data-store attribute missing");
        return;
    }

    const API_BASE = "http://localhost:8000/api/v1"; // In prod, this would be env var
    
    // Inject Styles
    const style = document.createElement('style');
    style.innerHTML = `
        #sa-widget-container {
            position: fixed;
            bottom: 20px;
            right: 20px;
            z-index: 9999;
            font-family: system-ui, -apple-system, sans-serif;
        }
        #sa-launcher {
            width: 60px;
            height: 60px;
            border-radius: 30px;
            background-color: #000;
            color: #fff;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            transition: transform 0.2s;
        }
        #sa-launcher:hover { transform: scale(1.05); }
        #sa-chat-window {
            display: none;
            width: 350px;
            height: 500px;
            background: #fff;
            border-radius: 12px;
            box-shadow: 0 5px 20px rgba(0,0,0,0.2);
            flex-direction: column;
            overflow: hidden;
            margin-bottom: 16px;
        }
        #sa-chat-header {
            padding: 16px;
            background: #f4f4f5;
            border-bottom: 1px solid #e4e4e7;
            font-weight: 600;
            display: flex;
            justify-content: space-between;
        }
        #sa-messages {
            flex: 1;
            padding: 16px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 12px;
        }
        .sa-message {
            max-width: 80%;
            padding: 8px 12px;
            border-radius: 12px;
            font-size: 14px;
            line-height: 1.4;
        }
        .sa-message.user {
            background: #000;
            color: #fff;
            align-self: flex-end;
            border-bottom-right-radius: 2px;
        }
        .sa-message.agent {
            background: #f4f4f5;
            color: #000;
            align-self: flex-start;
            border-bottom-left-radius: 2px;
        }
        #sa-input-area {
            padding: 16px;
            border-top: 1px solid #e4e4e7;
            display: flex;
            gap: 8px;
        }
        #sa-input {
            flex: 1;
            padding: 8px 12px;
            border: 1px solid #e4e4e7;
            border-radius: 20px;
            outline: none;
        }
        #sa-send {
            background: #000;
            color: #fff;
            border: none;
            border-radius: 20px;
            padding: 0 16px;
            cursor: pointer;
            font-weight: 600;
        }
    `;
    document.head.appendChild(style);

    // Create Container
    const container = document.createElement('div');
    container.id = 'sa-widget-container';
    document.body.appendChild(container);

    // Create Chat Window
    const chatWindow = document.createElement('div');
    chatWindow.id = 'sa-chat-window';
    chatWindow.innerHTML = `
        <div id="sa-chat-header">
            <span>Support</span>
            <span id="sa-close" style="cursor:pointer;">&times;</span>
        </div>
        <div id="sa-messages">
            <div class="sa-message agent">Hi! How can I help you today?</div>
        </div>
        <div id="sa-input-area">
            <input id="sa-input" type="text" placeholder="Type a message..." />
            <button id="sa-send">Send</button>
        </div>
    `;
    container.appendChild(chatWindow);

    // Create Launcher
    const launcher = document.createElement('div');
    launcher.id = 'sa-launcher';
    launcher.innerHTML = `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>`;
    container.appendChild(launcher);

    // State
    let isOpen = false;
    let sessionId = sessionStorage.getItem('sa_session_id');

    // Toggle
    function toggle() {
        isOpen = !isOpen;
        chatWindow.style.display = isOpen ? 'flex' : 'none';
        launcher.style.display = isOpen ? 'none' : 'flex';
        if (isOpen && !sessionId) {
            initSession();
        }
    }

    launcher.addEventListener('click', toggle);
    document.getElementById('sa-close').addEventListener('click', toggle);

    // API Calls
    async function initSession() {
        try {
            const res = await fetch(`${API_BASE}/widget/session`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ store_key: storeKey })
            });
            const data = await res.json();
            if (data.status === 'ok') {
                sessionId = 'sess_' + Math.random().toString(36).substr(2, 9);
                sessionStorage.setItem('sa_session_id', sessionId);
            }
        } catch (e) {
            console.error("ShopAssist: Failed to init session", e);
        }
    }

    async function sendMessage() {
        const input = document.getElementById('sa-input');
        const text = input.value.trim();
        if (!text) return;

        // UI Optimistic Update
        addMessage(text, 'user');
        input.value = '';

        // API Call (Stubbed for now, needs backend endpoint)
        // const res = await fetch(...)
        // const data = await res.json()
        
        // Mock Response
        setTimeout(() => {
            addMessage("I'm an AI assistant. I'm currently being built!", 'agent');
        }, 1000);
    }

    function addMessage(text, type) {
        const msgs = document.getElementById('sa-messages');
        const div = document.createElement('div');
        div.className = `sa-message ${type}`;
        div.textContent = text;
        msgs.appendChild(div);
        msgs.scrollTop = msgs.scrollHeight;
    }

    document.getElementById('sa-send').addEventListener('click', sendMessage);
    document.getElementById('sa-input').addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendMessage();
    });

})();
