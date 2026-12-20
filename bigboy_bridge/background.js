// Big Boy Bridge, experiment 5: list_tabs, activate_tab, set_group_collapsed.
const SERVER = "ws://127.0.0.1:8765";
let socket = null;

function connect() {
  if (socket && socket.readyState <= 1) return; // already connecting/open

  socket = new WebSocket(SERVER);

  socket.onmessage = async (event) => {
    let request;
    try {
      request = JSON.parse(event.data);
    } catch (error) {
      return;
    }

    let reply;
    try {
      reply = await handle(request);
    } catch (error) {
      reply = { ok: false, error: String(error) };
    }

    socket.send(JSON.stringify({ id: request.id, ...reply }));
  };

  socket.onclose = () => { socket = null; };
  socket.onerror = () => {};
}

async function handle(request) {
  if (request.action === "ping") {
    return { ok: true };
  }

  if (request.action === "activate_tab") {
    return await activateTab(request.tabId);
  }

  if (request.action === "set_group_collapsed") {
    await chrome.tabGroups.update(request.groupId, { collapsed: request.collapsed });
    return { ok: true };
  }

  if (request.action !== "list_tabs") {
    return { ok: false, error: "unknown action: " + request.action };
  }

  const tabs = await chrome.tabs.query({});
  const groups = await chrome.tabGroups.query({});
  const windows = await chrome.windows.getAll({
    windowTypes: ["normal", "popup", "app"],
  });

  return {
    ok: true,
    tabs: tabs.map((t) => ({
      id: t.id, windowId: t.windowId, index: t.index, title: t.title,
      url: t.url, active: t.active, groupId: t.groupId, audible: t.audible,
      discarded: t.discarded, status: t.status,
    })),
    groups: groups.map((g) => ({
      id: g.id, title: g.title, collapsed: g.collapsed, windowId: g.windowId,
    })),
    windows: windows.map((w) => ({ id: w.id, type: w.type, focused: w.focused })),
  };
}

async function activateTab(tabId) {
  if (typeof tabId !== "number") {
    return { ok: false, error: "tabId must be a number" };
  }

  const tab = await chrome.tabs.get(tabId); // throws if the tab no longer exists
  let expanded = false;

  if (tab.groupId !== chrome.tabGroups.TAB_GROUP_ID_NONE) {
    const group = await chrome.tabGroups.get(tab.groupId);

    if (group.collapsed) {
      await chrome.tabGroups.update(group.id, { collapsed: false });
      expanded = true;
    }
  }

  await chrome.tabs.update(tabId, { active: true });
  await chrome.windows.update(tab.windowId, { focused: true });

  return { ok: true, title: tab.title, expandedGroup: expanded,
           groupId: tab.groupId, windowId: tab.windowId };
}

// A service worker is stopped when idle, so retry the connection on a timer.
chrome.alarms.create("reconnect", { periodInMinutes: 0.5 });
chrome.alarms.onAlarm.addListener(connect);
chrome.runtime.onStartup.addListener(connect);
chrome.runtime.onInstalled.addListener(connect);
connect();