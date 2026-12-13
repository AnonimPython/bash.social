
/* Terminal client: rendering, input, websocket, themes. */
/* Клиент терминала: рендер, ввод, вебсокет, темы. */
(function () {
  var $ = function (sel) { return document.querySelector(sel); };

  var HIST_KEY = "bs_hist";
  var HIST_MAX = 7;

  /* Commands that carry a secret or private content are never remembered. */
  var PRIVATE_CMDS = ["password", "msg", "contact"];

  /* /img messages are stored as "[img] /media/<sha256>.jpg". Only local
     content-addressed paths match, so nothing from the outside can be loaded. */
  var IMG_RE = /^\[img\] (\/media\/[a-f0-9]{64}\.jpg)$/;

  /* /table messages look like "[table] [[\"A\",\"B\"],[\"1\",\"2\"]]".
     Cells are text; a cell that is exactly [link:https://...] becomes a link. */
  var TABLE_RE = /^\[table\] (\[.*\])$/;
  var LINK_RE = /^\[link:(https?:\/\/[^\s\]]+)\]$/i;
  var TABLE_MAX_ROWS = 15;
  var TABLE_MAX_COLS = 8;
  var TABLE_CELL_MAX = 600;

  function loadHist() {
    try {
      var saved = JSON.parse(sessionStorage.getItem(HIST_KEY) || "[]");
      return Array.isArray(saved) ? saved : [];
    } catch (e) { return []; }
  }

  var state = {
    token: localStorage.getItem("bs_token") || "",
    theme: localStorage.getItem("bs_theme") || "kali",
    lang: "ru",
    nick: null,
    prompt: "guest@bash.social:~$",
    chat: null,
    connected: false,
    notifications: true,
    lastNotify: {},
    cmds: {},
    hist: loadHist(),
    hi: -1,
    ws: null,
    retry: 0,
    clockTimer: null,
  };

  /* Client chrome is translated here; command output arrives pre-translated
     from the server (payload.lang tells us which language the user picked). */
  /* Клиентский интерфейс переводится здесь; вывод команд приходит уже
     переведённым с сервера (payload.lang сообщает выбранный язык). */
  function L(ru, en) {
    return state.lang === "en" ? en : ru;
  }

  function applyLang(lang) {
    if (!lang) return;
    state.lang = lang;
    document.documentElement.lang = lang === "en" ? "en" : "ru";
    applyTheme(state.theme);
    loadCommands();
  }

  init();

  function init() {
    applyTheme(state.theme);
    loadCommands();
    restoreSession();
    startClock();

    window.addEventListener("click", function () { $("#cmd").focus(); });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Tab" && document.activeElement !== $("#cmd")) {
        e.preventDefault();
        $("#cmd").focus();
      }
    });

    $("#cmd").addEventListener("keydown", onKey);
    $("#cmd").addEventListener("input", onInput);
    connect();
  }

  /* ---------------------------------------------------------------
     Session restore + command metadata
  --------------------------------------------------------------- */
  function restoreSession() {
    if (!state.token) return;
    fetch("/api/me", { headers: { "Authorization": "Bearer " + state.token } })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (d.me) {
          state.nick = d.me.nick;
          applyLang(d.lang);
          applyTheme(d.theme || state.theme);
          setPrompt(d.prompt);
          state.chat = d.chat || null;
          if (d.notifications !== undefined) state.notifications = d.notifications;
          printBanner(L("Сессия восстановлена. Привет, ", "Session restored. Hi, ") + d.me.nick + "!");
        }
      })
      .catch(function () {});
  }

  function loadCommands() {
    fetch("/api/commands?lang=" + encodeURIComponent(state.lang))
      .then(function (r) { return r.json(); })
      .then(function (list) {
        state.cmds = {};
        list.forEach(function (c) {
          state.cmds[c.name] = c;
          (c.aliases || []).forEach(function (a) { state.cmds[a] = c; });
        });
      })
      .catch(function () {});
  }

  /* ---------------------------------------------------------------
     Websocket
  --------------------------------------------------------------- */
  function connect() {
    var proto = location.protocol === "https:" ? "wss" : "ws";
    var ws = new WebSocket(proto + "://" + location.host + "/ws");
    state.ws = ws;

    ws.onopen = function () {
      state.connected = true;
      state.retry = 0;
      setStatus(L("ws: соединено", "ws: connected"));
      if (state.token) {
        ws.send(JSON.stringify({ type: "auth", token: state.token }));
      }
    };

    ws.onmessage = function (ev) {
      var msg;
      try { msg = JSON.parse(ev.data); } catch (e) { return; }
      handle(msg);
    };

    ws.onclose = function () {
      state.connected = false;
      setStatus(L("ws: нет связи", "ws: disconnected"));
      scheduleReconnect();
    };

    ws.onerror = function () { ws.close(); };
  }

  function scheduleReconnect() {
    var delay = Math.min(1000 * Math.pow(2, state.retry++), 10000);
    setTimeout(connect, delay);
  }

  function send(obj) {
    if (state.connected && state.ws && state.ws.readyState === 1) {
      state.ws.send(JSON.stringify(obj));
      return;
    }
    fetch("/api/command", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ input: obj.input || "", token: obj.token || "" }),
    })
      .then(function (r) { return r.json(); })
      .then(function (m) { handle({ type: "out", ...m }); })
      .catch(function () {});
  }

  /* ---------------------------------------------------------------
     Message handling
  --------------------------------------------------------------- */
  function handle(msg) {
    switch (msg.type) {
      case "auth_ok":
        state.nick = msg.me.nick;
        applyTheme(msg.me.theme || state.theme);
        break;
      case "out":
        handleOut(msg);
        break;
      case "msg":
        handleMsg(msg);
        break;
      case "notice":
        handleNotice(msg);
        break;
      case "err":
        print([{ style: "err", text: msg.text }]);
        break;
    }
  }

  function handleOut(m) {
    if (m.session) {
      if (m.session.token) {
        var changed = m.session.token !== state.token;
        state.token = m.session.token;
        localStorage.setItem("bs_token", state.token);
        state.nick = m.session.nick || state.nick;
        //* Re-bind this socket to the fresh session so realtime pushes work.
        //? Перепривязываем сокет к свежей сессии, чтобы работали живые сообщения.
        if (changed && state.connected && state.ws && state.ws.readyState === 1) {
          state.ws.send(JSON.stringify({ type: "auth", token: state.token }));
        }
      } else {
        state.token = "";
        localStorage.removeItem("bs_token");
      }
    }
    if (m.logout) {
      state.token = "";
      state.nick = null;
      state.chat = null;
      localStorage.removeItem("bs_token");
    }
    if (m.theme) {
      applyTheme(m.theme);
      localStorage.setItem("bs_theme", m.theme);
    }
    if (m.lang) applyLang(m.lang);
    if (m.me) state.nick = m.me.nick;
    if (m.prompt) setPrompt(m.prompt);
    if (m.chat !== undefined) state.chat = m.chat;
    if (m.notifications !== undefined) state.notifications = m.notifications;
    if (m.lines && m.lines.length) print(m.lines);
  }

  /* Real-time incoming: render inline when we're viewing that chat,
     otherwise show ONE notification per sender per NOTIFY_COOLDOWN ms. */
  /* Входящие в реальном времени: рисуем рядом, если мы в этом чате,
     иначе показываем ОДНО уведомление от отправителя за NOTIFY_COOLDOWN мс. */
  var NOTIFY_COOLDOWN = 5 * 60 * 1000;

  function handleMsg(m) {
    var active = state.chat && m.ref && state.chat.ref === m.ref;
    if (active) {
      print([{
        seg: [
          { style: "accent", text: m.from + ": " },
          { style: "plain", text: m.text },
          { style: "dim", text: "  " + m.ts },
        ],
      }]);
    } else {
      if (!state.notifications) return;
      var now = Date.now();
      var last = state.lastNotify[m.from] || 0;
      if (now - last < NOTIFY_COOLDOWN) return;
      state.lastNotify[m.from] = now;
      print([
        { style: "notice", text: "  " + m.from + L(" написал(а) сообщение", " sent a message") },
        { style: "dim", text: L("  ответить: /msg ", "  reply: /msg ") + m.from + " привет" },
      ]);
    }
  }

  /* Live notices: friend requests, accepted friendship, someone left a chat. */
  function handleNotice(m) {
    if (m.kind === "friend_request") {
      print([
        { style: "notice", text: "  " + m.from + L(" хочет добавить тебя в друзья", " wants to add you as a friend") },
        { style: "dim", text: L("  принять: /accept ", "  accept: /accept ") + m.from + L(" · отклонить: /reject ", " · decline: /reject ") + m.from },
        { style: "dim", text: L("  начать чат: /contact ", "  start a chat: /contact ") + m.from },
      ]);
    } else if (m.kind === "friend_accept") {
      print([
        { style: "notice", text: "  " + m.from + L(" принял(а) заявку в друзья", " accepted your friend request") },
        { style: "dim", text: L("  начать общение: /contact ", "  start messaging: /contact ") + m.from },
      ]);
    } else if (m.kind === "friend_reject") {
      print([
        { style: "notice", text: "  " + m.from + L(" отклонил(а) заявку в друзья", " declined your friend request") },
        { style: "dim", text: L("  статус заявок: /requests", "  request status: /requests") },
      ]);
    } else if (m.kind === "leave") {
      print([
        { style: "notice", text: "  " + m.from + L(" вышел(а) из чата", " left the chat") },
        { style: "dim", text: m.group ? L("  в группе «", "  in group «") + m.group + "»" : L("  ответить: /msg ", "  reply: /msg ") + m.from + " привет" },
      ]);
    }
  }

  function parseTable(text) {
    var m = TABLE_RE.exec(text || "");
    if (!m) return null;
    var rows;
    try { rows = JSON.parse(m[1]); } catch (e) { return null; }
    if (!Array.isArray(rows) || rows.length < 2 || rows.length > TABLE_MAX_ROWS) return null;
    var cols = Array.isArray(rows[0]) ? rows[0].length : 0;
    if (cols < 1 || cols > TABLE_MAX_COLS) return null;
    for (var i = 0; i < rows.length; i++) {
      if (!Array.isArray(rows[i]) || rows[i].length !== cols) return null;
      for (var j = 0; j < cols; j++) {
        var cell = rows[i][j];
        if (typeof cell !== "string" || cell.length > TABLE_CELL_MAX) return null;
      }
    }
    return rows;
  }

  function buildTable(rows) {
    var wrap = document.createElement("div");
    wrap.className = "chat-table";
    var table = document.createElement("table");
    var thead = document.createElement("thead");
    var tbody = document.createElement("tbody");
    var header = rows[0];
    var labels = [];

    var htr = document.createElement("tr");
    for (var c = 0; c < header.length; c++) {
      labels.push(header[c]);
      var th = document.createElement("th");
      th.textContent = header[c];
      htr.appendChild(th);
    }
    thead.appendChild(htr);

    for (var r = 1; r < rows.length; r++) {
      var tr = document.createElement("tr");
      for (var k = 0; k < header.length; k++) {
        var td = document.createElement("td");
        var value = String(rows[r][k]);
        td.dataset.label = labels[k];
        var link = LINK_RE.exec(value);
        if (link) {
          var a = document.createElement("a");
          a.href = link[1];
          a.textContent = link[1];
          a.target = "_blank";
          a.rel = "noopener noreferrer nofollow";
          td.appendChild(a);
        } else {
          td.textContent = value;
        }
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }

    table.appendChild(thead);
    table.appendChild(tbody);
    wrap.appendChild(table);
    return wrap;
  }

  function printBanner(text) {
    print([{ style: "dim", text: text }]);
  }

  /* Telegram-like markdown removed: message text renders as plain text.
     Маркдаун-форматирование убрано: текст сообщений рендерится как есть. */
  function print(lines) {
    var out = $("#output");
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i];
      if (!line) continue;
      if (line.style === "clear") { out.textContent = ""; continue; }

      var row = document.createElement("div");
      row.className = "line " + (line.style || "plain");

      var segs = line.seg
        ? line.seg
        : [{ style: line.style || "plain", text: line.text || "" }];

      for (var j = 0; j < segs.length; j++) {
        var s = segs[j];
        var match = (s.style || "plain") === "plain" ? IMG_RE.exec(s.text || "") : null;
        if (match) {
          var img = document.createElement("img");
          img.className = "chat-img";
          img.src = match[1];
          img.loading = "lazy";
          img.decoding = "async";
          img.referrerPolicy = "no-referrer";
          img.alt = L("фото", "photo");
          row.appendChild(img);
          continue;
        }
        var table = (s.style || "plain") === "plain" ? parseTable(s.text || "") : null;
        if (table) {
          row.appendChild(buildTable(table));
          continue;
        }
        var span = document.createElement("span");
        span.className = s.style || "plain";
        span.textContent = s.text;
        row.appendChild(span);
      }
      out.appendChild(row);
    }
    out.scrollTop = out.scrollHeight;
  }

  /* ---------------------------------------------------------------
     Input: submit, history, tab-completion, live hint
  --------------------------------------------------------------- */
  function onKey(e) {
    if (e.key === "Enter") submit();
    else if (e.key === "ArrowUp") { navHist(-1); e.preventDefault(); }
    else if (e.key === "ArrowDown") { navHist(1); e.preventDefault(); }
    else if (e.key === "Tab") { complete(); e.preventDefault(); }
  }

  function submit() {
    var input = $("#cmd").value.trim();
    if (!input) return;

    var isMessage = !input.startsWith("/") || input.indexOf("/msg ") === 0;
    var isSecret = input.indexOf("/password") === 0;

    if (isCommand(input)) pushHist(input);
    state.hi = -1;

    if (!isMessage) echoPrompt(isSecret ? "/password ******" : input);

    $("#cmd").value = "";
    $("#hint").textContent = "";

    send({ type: "cmd", input: input, token: state.token });
  }

  /* Only non-private commands go into the tab history. */
  function isCommand(input) {
    if (input.charAt(0) !== "/") return false;
    var name = input.slice(1).split(/\s+/)[0].toLowerCase();
    return PRIVATE_CMDS.indexOf(name) === -1;
  }

  /* Tab-scoped history: survives reloads, holds at most HIST_MAX entries. */
  function pushHist(cmd) {
    state.hist.unshift(cmd);
    if (state.hist.length > HIST_MAX) state.hist.length = HIST_MAX;
    try { sessionStorage.setItem(HIST_KEY, JSON.stringify(state.hist)); } catch (e) {}
  }

  function echoPrompt(cmd) {
    print([{
      style: "echo",
      seg: [
        { style: "dim", text: state.prompt + " " },
        { style: "plain", text: cmd },
      ],
    }]);
  }

  function navHist(dir) {
    if (!state.hist.length) return;
    state.hi += dir;
    if (state.hi < 0) { state.hi = -1; $("#cmd").value = ""; return; }
    if (state.hi >= state.hist.length) { state.hi = state.hist.length - 1; }
    $("#cmd").value = state.hist[state.hi];
  }

  function complete() {
    var raw = $("#cmd").value.trim().replace(/^\//, "");
    if (!raw) return;
    var names = Object.keys(state.cmds).filter(function (n) {
      return n.indexOf(raw.toLowerCase()) === 0;
    });
    if (names.length === 1) {
      $("#cmd").value = "/" + names[0] + " ";
      onInput();
    } else if (names.length > 1) {
      print([{ style: "dim", text: "  " + names.join("   ") }]);
    }
  }

  function onInput() {
    var v = $("#cmd").value.trim();
    $("#hint").textContent = "";
    if (!v.startsWith("/")) return;

    var m = v.slice(1).match(/^([a-z_]+)/i);
    if (!m) return;

    var c = state.cmds[m[1].toLowerCase()];
    if (c) {
      $("#hint").textContent = c.usage + (c.help ? "   # " + c.help : "");
    } else if (v.indexOf(" ") !== -1) {
      $("#hint").textContent = L("неизвестная команда — набери /help", "unknown command — type /help");
    }
  }

  /* ---------------------------------------------------------------
     Prompt, theme, status, clock
  --------------------------------------------------------------- */
  function setPrompt(p) {
    state.prompt = p;
    $("#prompt").textContent = p;
    $("#title").textContent = p + L(" — bash.social", " — bash.social");
  }

  function applyTheme(name) {
    state.theme = name;
    document.body.setAttribute("data-theme", name);
    $("#theme-label").textContent = L("тема: ", "theme: ") + name;
    if (window.applyThemeFx) window.applyThemeFx(name);
  }

  function setStatus(text) {
    $("#status").textContent = text;
  }

  function startClock() {
    updateClock();
    state.clockTimer = setInterval(updateClock, 1000);
  }

  function updateClock() {
    var now = new Date();
    $("#clock").textContent = now.toLocaleTimeString();
  }
})();
