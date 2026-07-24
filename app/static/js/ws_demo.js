(() => {
  let socket = null;

  const authStatus = document.getElementById("authStatus");
  const wsStatus = document.getElementById("wsStatus");
  const messagesList = document.getElementById("messagesList");
  const accessTokenInput = document.getElementById("accessToken");

  function setAuthStatus(text) {
    authStatus.textContent = text;
  }

  function setWsStatus(text, tone) {
    wsStatus.textContent = text;
    wsStatus.className = `badge text-bg-${tone}`;
  }

  function getAccessToken() {
    return accessTokenInput.value.trim();
  }

  function setAccessToken(token) {
    accessTokenInput.value = token || "";
    if (token) {
      sessionStorage.setItem("access_token", token);
    } else {
      sessionStorage.removeItem("access_token");
    }
  }

  function updateTokenFromResponse(response) {
    const refreshed = response.headers.get("X-Access-Token");
    if (refreshed) {
      setAccessToken(refreshed);
      setAuthStatus("Token renovado (X-Access-Token)");
    }
  }

  async function apiFetch(url, options = {}) {
    const headers = Object.assign({}, options.headers || {});
    const token = getAccessToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
    if (options.body && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    const response = await fetch(url, { ...options, headers });
    updateTokenFromResponse(response);
    return response;
  }

  function renderMessage(item) {
    const li = document.createElement("li");
    li.className = "list-group-item";
    li.innerHTML = `
      <div class="d-flex justify-content-between">
        <strong>${item.sender}</strong>
        <small class="text-muted">${item.timestamp}</small>
      </div>
      <div>${item.content}</div>
      <small class="text-muted">${item.message_id} · words=${item.metadata?.word_count ?? "-"}</small>
    `;
    messagesList.prepend(li);
  }

  accessTokenInput.addEventListener("change", () => {
    const token = getAccessToken();
    setAccessToken(token);
    setAuthStatus(token ? "Token listo (campo JWT)" : "Sin token");
  });

  document.getElementById("loginBtn").addEventListener("click", async () => {
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;
    const response = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    const body = await response.json();
    if (!response.ok) {
      setAuthStatus(body.error?.message || "Login fallido");
      return;
    }
    setAccessToken(body.data.access_token);
    setAuthStatus("Autenticado — token cargado en el campo");
  });

  document.getElementById("connectBtn").addEventListener("click", () => {
    const sessionId = document.getElementById("sessionId").value.trim();
    const token = getAccessToken();
    if (!sessionId) {
      setAuthStatus("Indique un session_id");
      return;
    }
    if (!token) {
      setAuthStatus("Pegue un JWT en el campo o use Login");
      setWsStatus("sin token", "warning");
      return;
    }
    if (socket) {
      socket.close();
    }
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const url = `${protocol}://${window.location.host}/ws/sessions/${encodeURIComponent(sessionId)}?token=${encodeURIComponent(token)}`;
    socket = new WebSocket(url);
    socket.onopen = () => setWsStatus("conectado", "success");
    socket.onclose = (event) => {
      if (event.code === 1006 || event.code === 4401) {
        setWsStatus("rechazado (auth)", "danger");
        setAuthStatus("WS rechazado: revise el JWT del campo token");
        return;
      }
      setWsStatus("desconectado", "secondary");
    };
    socket.onerror = () => setWsStatus("error", "danger");
    socket.onmessage = (event) => {
      const payload = JSON.parse(event.data);
      if (payload.type === "message.created" && payload.data) {
        renderMessage(payload.data);
      }
    };
  });

  document.getElementById("disconnectBtn").addEventListener("click", () => {
    if (socket) {
      socket.close();
      socket = null;
    }
    setWsStatus("desconectado", "secondary");
  });

  document.getElementById("loadBtn").addEventListener("click", async () => {
    const sessionId = document.getElementById("sessionId").value.trim();
    const response = await apiFetch(`/api/messages/${encodeURIComponent(sessionId)}`);
    const body = await response.json();
    if (!response.ok) {
      setAuthStatus(body.error?.message || "Error al cargar");
      return;
    }
    messagesList.innerHTML = "";
    body.data.items.forEach(renderMessage);
  });

  document.getElementById("sendBtn").addEventListener("click", async () => {
    const sessionId = document.getElementById("sessionId").value.trim();
    const content = document.getElementById("content").value.trim();
    const sender = document.getElementById("sender").value;
    if (!content) {
      return;
    }
    const payload = {
      message_id: `msg-${Date.now()}`,
      session_id: sessionId,
      content,
      timestamp: new Date().toISOString(),
      sender,
    };
    const response = await apiFetch("/api/messages", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    const body = await response.json();
    if (!response.ok) {
      setAuthStatus(body.error?.message || "Error al enviar");
      return;
    }
    document.getElementById("content").value = "";
  });

  const saved = sessionStorage.getItem("access_token") || "";
  if (saved) {
    setAccessToken(saved);
    setAuthStatus("Token restaurado de sesión previa");
  }
})();
