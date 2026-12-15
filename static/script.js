//Konstanten und Variablen definieren
const chatWindow = document.getElementById('chat-window');
const chatForm = document.getElementById('chat-form');
const userInput = document.getElementById('user-input');
const historyList = document.getElementById('history-list');

let chatHistory = [];
let currentChatId = null;

//Nachricht im UI darstellen
function addMessage(text, sender) {
    const wrapper = document.createElement('div');
    wrapper.className = `message ${sender}`;

    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    bubble.textContent = text;

    wrapper.appendChild(bubble);
    chatWindow.appendChild(wrapper);
    chatWindow.scrollTop = chatWindow.scrollHeight;
}

//Definiert wann die Bubble mit den 3 Punkten angezeigt wird, wenn das LLM "denkt"
function showTypingIndicator() {
    const wrapper = document.createElement('div');
    wrapper.className = 'message bot typing-indicator';
    wrapper.id = 'typing-indicator';

    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    bubble.innerHTML = '<span class="dot">.</span><span class="dot">.</span><span class="dot">.</span>';

    wrapper.appendChild(bubble);
    chatWindow.appendChild(wrapper);
    chatWindow.scrollTop = chatWindow.scrollHeight;
}

//Funktion um die Bubble mit den 3 Punkten zu entfernen, wenn das LLM fertig ist mit "denken"
function removeTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) {
        indicator.remove();
    }
}

//Verwaltung des Chatverlaufs in der Sidebar
function addToHistory(title, question, answer) {
    const historyItem = document.createElement('div');
    historyItem.className = 'history-item';
    historyItem.dataset.id = chatHistory.length;

    const titleSpan = document.createElement('span');
    titleSpan.className = 'history-item-title';
    titleSpan.textContent = title;

    const actionsDiv = document.createElement('div');
    actionsDiv.className = 'history-actions';

    //Umbenennungs Knopf inklusive EventListener auf einen click
    const renameButton = document.createElement('button');
    renameButton.className = 'history-action-button';
    renameButton.textContent = '...';
    renameButton.title = 'Umbenennen';
    renameButton.addEventListener('click', (e) => {
        e.stopPropagation();
        renameChat(historyItem.dataset.id);
    });

    //Löschen Knopf, inklusive Eventlistener, damit der Knopf auch anklickbar ist
    const deleteButton = document.createElement('button');
    deleteButton.className = 'history-action-button';
    deleteButton.textContent = 'x';
    deleteButton.title = 'Löschen';
    deleteButton.addEventListener('click', (e) => {
        e.stopPropagation();
        deleteChat(historyItem.dataset.id);
    });

    actionsDiv.appendChild(renameButton);
    actionsDiv.appendChild(deleteButton);

    historyItem.appendChild(titleSpan);
    historyItem.appendChild(actionsDiv);

    historyItem.addEventListener('click', () => {
        loadChatHistory(historyItem.dataset.id);
    });

    historyList.insertBefore(historyItem, historyList.firstChild.nextSibling);
    chatHistory.push({ id: chatHistory.length, title, messages: [{ question, answer }] });
}

//Neuen Chat erstellen
function createNewChat() {
    document.querySelectorAll('.history-item').forEach(item => {
        item.classList.remove('active');
    });
    currentChatId = null;
    chatWindow.innerHTML = '';
    userInput.value = '';
    userInput.focus();
}

//Funktion zur Umbenennung des Chats
function renameChat(id) {
    const chat = chatHistory.find(c => c.id == id);
    if (!chat) return;

    const newTitle = prompt('Neuen Titel eingeben:', chat.title);
    if (newTitle !== null && newTitle.trim() !== '') {
        chat.title = newTitle.trim();
        updateHistoryList();
    }
}

//Funktion zur Löschung des Chats
function deleteChat(id) {
    if (!confirm('Möchtest du diesen Chat wirklich löschen?')) return;

    chatHistory = chatHistory.filter(c => c.id != id);
    if (currentChatId == id) {
        currentChatId = null;
        chatWindow.innerHTML = '';
    }
    updateHistoryList();
}

//Laden des Chatverlaufs
function loadChatHistory(id) {
    const chat = chatHistory.find(c => c.id == id);
    if (!chat) return;

    document.querySelectorAll('.history-item').forEach(item => {
        item.classList.remove('active');
    });

    const selectedItem = document.querySelector(`.history-item[data-id="${id}"]`);
    if (selectedItem) {
        selectedItem.classList.add('active');
    }

    currentChatId = id;
    chatWindow.innerHTML = '';

    chat.messages.forEach(msg => {
        addMessage(msg.question, 'user');
        addMessage(msg.answer, 'bot');
    });
}

//Chatverlauf aktualisieren
function updateHistoryList() {
    historyList.innerHTML = '';
    const newChatButton = document.createElement('div');
    newChatButton.className = 'new-chat-button';
    newChatButton.textContent = 'Neuer Chat hinzufügen';
    newChatButton.addEventListener('click', createNewChat);
    historyList.appendChild(newChatButton);

    chatHistory.forEach(chat => {
        const historyItem = document.createElement('div');
        historyItem.className = 'history-item';
        historyItem.dataset.id = chat.id;

        if (chat.id == currentChatId) {
            historyItem.classList.add('active');
        }

        const titleSpan = document.createElement('span');
        titleSpan.className = 'history-item-title';
        titleSpan.textContent = chat.title;

        const actionsDiv = document.createElement('div');
        actionsDiv.className = 'history-actions';

        const renameButton = document.createElement('button');
        renameButton.className = 'history-action-button';
        renameButton.textContent = '...';
        renameButton.title = 'Umbenennen';
        renameButton.addEventListener('click', (e) => {
            e.stopPropagation();
            renameChat(historyItem.dataset.id);
        });

        const deleteButton = document.createElement('button');
        deleteButton.className = 'history-action-button';
        deleteButton.textContent = 'x';
        deleteButton.title = 'Löschen';
        deleteButton.addEventListener('click', (e) => {
            e.stopPropagation();
            deleteChat(historyItem.dataset.id);
        });

        actionsDiv.appendChild(renameButton);
        actionsDiv.appendChild(deleteButton);

        historyItem.appendChild(titleSpan);
        historyItem.appendChild(actionsDiv);

        historyItem.addEventListener('click', () => {
            loadChatHistory(historyItem.dataset.id);
        });

        historyList.appendChild(historyItem);
    });
}

//Chatformular zum Frage senden (die Hauptfunktion mit Kontakt zum Backend, das mit dem Chatbot in Kontakt steht)
chatForm.addEventListener('submit', async e => {
    e.preventDefault();
    const msg = userInput.value.trim();
    if (!msg) return;

    addMessage(msg, 'user');
    userInput.value = '';
    userInput.disabled = true;
    showTypingIndicator();

    try {
        const resp = await fetch('/api/chat', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({message: msg})
        });

        if (!resp.ok) throw new Error(`Server ${resp.status}`);

        const data = await resp.json();
        removeTypingIndicator();
        const botReply = data.reply ?? '[keine Antwort]';

        addMessage(botReply, 'bot');

        if (currentChatId === null) {
            const newTitle = msg.substring(0, 20) + (msg.length > 20 ? '...' : '');
            addToHistory(newTitle, msg, botReply);
            currentChatId = chatHistory.length - 1;
        } else {
            const chat = chatHistory.find(c => c.id == currentChatId);
            if (chat) {
                chat.messages.push({ question: msg, answer: botReply });
            }
        }
    } catch(err) {
        console.error(err);
        removeTypingIndicator();
        addMessage('❌ Fehler beim Abrufen der Antwort.', 'bot');
    }

    userInput.disabled = false;
    userInput.focus();
});

//PDF Upload - Noch nicht fertig ausgebaut
const uploadButton = document.querySelector('.upload-button');
const fileInput = document.getElementById('file-input');

uploadButton.addEventListener('click', (e) => {
    e.preventDefault();
    fileInput.click();
});

fileInput.addEventListener('change', async (e) => {
    if (!e.target.files.length) return;

    const file = e.target.files[0];
    addMessage(`Lade ${file.name} hoch …`, 'user');

    const formData = new FormData();
    formData.append('file', file);

    try {
        const resp = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        if (!resp.ok) throw new Error(`Upload-Fehler ${resp.status}`);

        const data = await resp.json();
        if (data.status === "ok") {
            addMessage(`PDF "${data.filename}" erfolgreich indexiert.`, 'bot');
        } else {
            addMessage(`Upload fehlgeschlagen: ${data.error}`, 'bot');
        }
    } catch(err) {
        console.error(err);
        addMessage('Beim Hochladen ist ein Fehler aufgetreten.', 'bot');
    }

    e.target.value = ''; // Reset
});

//Initialisierung des Chatverlaufs
updateHistoryList();