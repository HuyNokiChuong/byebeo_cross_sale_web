const form = document.getElementById("recommendation-form");
const resultsEl = document.getElementById("results");
const logEl = document.getElementById("log");
const resultCountEl = document.getElementById("result-count");
const cardTemplate = document.getElementById("card-template");

const metaRequestId = document.getElementById("meta-request-id");
const metaTracking = document.getElementById("meta-tracking");
const metaModel = document.getElementById("meta-model");
const metaBucket = document.getElementById("meta-bucket");

const presetCosmetics = document.getElementById("preset-cosmetics");
const presetOutfit = document.getElementById("preset-outfit");
const presetFmcg = document.getElementById("preset-fmcg");
const clearLog = document.getElementById("clear-log");
const seedTraffic = document.getElementById("seed-traffic");
const bigQueryForm = document.getElementById("bigquery-form");
const bigQueryLoadStatusButton = document.getElementById("bq-load-status");
const bigQueryReloadButton = document.getElementById("bq-reload");
const bigQueryDisableButton = document.getElementById("bq-disable");
const bigQueryBackend = document.getElementById("bq-backend");
const bigQueryLoaded = document.getElementById("bq-loaded");
const bigQueryRows = document.getElementById("bq-rows");
const bigQueryMessage = document.getElementById("bq-message");

const state = {
  requestId: null,
  trackingToken: null,
  userId: null,
  deviceId: null,
  placement: null,
};

function uuid() {
  if (window.crypto && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (char) {
    const value = (Math.random() * 16) | 0;
    const result = char === "x" ? value : (value & 0x3) | 0x8;
    return result.toString(16);
  });
}

function nowIso() {
  return new Date().toISOString();
}

function log(message, kind = "ok") {
  const prefix = kind === "error" ? "[error]" : "[ok]";
  const line = `${new Date().toLocaleTimeString()} ${prefix} ${message}`;
  const span = document.createElement("span");
  span.className = kind === "error" ? "error" : "ok";
  span.textContent = line;
  if (logEl.childNodes.length > 140) {
    logEl.removeChild(logEl.firstChild);
  }
  logEl.appendChild(span);
  logEl.appendChild(document.createTextNode("\n"));
  logEl.scrollTop = logEl.scrollHeight;
}

function setField(name, value) {
  const field = form.elements.namedItem(name);
  if (field) {
    field.value = value;
  }
}

function applyPreset(type) {
  if (type === "cosmetics") {
    setField("channel", "web");
    setField("placement", "pdp");
    setField("strategy", "cross_sell");
    setField("user_id", "u1");
    setField("device_id", "d1");
    setField("sku_id", "sku_cleanser_01");
    setField("category_id", "skincare");
    setField("cart_qty", "1");
    setField("cart_price", "120000");
    setField("price_band", "mid");
  }

  if (type === "outfit") {
    setField("channel", "app");
    setField("placement", "pdp");
    setField("strategy", "similar");
    setField("user_id", "u3");
    setField("device_id", "d3");
    setField("sku_id", "sku_tee_01");
    setField("category_id", "top");
    setField("cart_qty", "1");
    setField("cart_price", "190000");
    setField("price_band", "mid");
  }

  if (type === "fmcg") {
    setField("channel", "web");
    setField("placement", "checkout");
    setField("strategy", "cross_sell");
    setField("user_id", "");
    setField("device_id", "gd-01");
    setField("sku_id", "sku_snack_01");
    setField("category_id", "fmcg");
    setField("cart_qty", "2");
    setField("cart_price", "45000");
    setField("price_band", "low");
  }
}

function payloadFromForm() {
  const data = new FormData(form);
  const userId = String(data.get("user_id") || "").trim();
  const deviceId = String(data.get("device_id") || "").trim();
  const skuId = String(data.get("sku_id") || "").trim();
  const categoryId = String(data.get("category_id") || "").trim();
  const qty = Number(data.get("cart_qty") || 1);
  const price = Number(data.get("cart_price") || 1);

  if (!deviceId) {
    throw new Error("Device ID is required");
  }

  return {
    request_id: uuid(),
    timestamp: nowIso(),
    channel: data.get("channel"),
    placement: data.get("placement"),
    strategy: data.get("strategy"),
    user: {
      user_id: userId || null,
      device_id: deviceId,
    },
    context: {
      sku_id: skuId || null,
      category_id: categoryId || null,
      cart_items: skuId
        ? [{
            sku_id: skuId,
            qty: Number.isFinite(qty) && qty > 0 ? qty : 1,
            price: Number.isFinite(price) && price > 0 ? price : 1,
          }]
        : [],
      price_band: data.get("price_band") || null,
    },
    limit: Number(data.get("limit") || 8),
  };
}

async function postJSON(path, payload) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const body = await response.json();
  if (!response.ok) {
    throw new Error(body.detail || "Request failed");
  }
  return body;
}

async function getJSON(path) {
  const response = await fetch(path);
  const body = await response.json();
  if (!response.ok) {
    throw new Error(body.detail || "Request failed");
  }
  return body;
}

async function sendEvent(eventType, item) {
  if (!state.requestId || !state.trackingToken) {
    log("No active recommendation session", "error");
    return;
  }

  const payload = {
    event_id: uuid(),
    event_time: nowIso(),
    event_type: eventType,
    user: {
      user_id: state.userId || null,
      device_id: state.deviceId,
    },
    placement: state.placement,
    request_id: state.requestId,
    tracking_token: state.trackingToken,
    sku_id: item.sku_id,
    order_id: eventType === "purchase" ? `ord-${uuid().slice(0, 8)}` : null,
    qty: 1,
    price: item.price,
  };

  try {
    await postJSON("/v1/events", payload);
    log(`${eventType} sent for ${item.sku_id}`);
  } catch (error) {
    log(`${eventType} failed: ${error.message}`, "error");
  }
}

function clearResults() {
  while (resultsEl.firstChild) {
    resultsEl.removeChild(resultsEl.firstChild);
  }
}

function updateMeta(response) {
  metaRequestId.textContent = response.request_id;
  metaTracking.textContent = response.tracking_token;
  metaModel.textContent = `${response.model_version} / ${response.ranker_version}`;
  metaBucket.textContent = response.experiment_bucket;
}

function renderResults(items) {
  clearResults();

  items.forEach((item, index) => {
    const node = cardTemplate.content.cloneNode(true);
    node.querySelector(".sku").textContent = item.sku_id;
    node.querySelector(".score").textContent = `Score: ${item.score}`;
    node.querySelector(".price").textContent = `Price: ${item.price.toLocaleString("en-US")} ${item.currency}`;
    node.querySelector(".reasons").textContent = `Reason: ${item.reason_codes.join(", ") || "n/a"}`;

    node.querySelectorAll(".card-actions button").forEach((button) => {
      button.addEventListener("click", () => sendEvent(button.dataset.event, item));
    });

    resultsEl.appendChild(node);

    // Auto impression for top 2 items to emulate frontend tracking.
    if (index < 2) {
      sendEvent("impression", item);
    }
  });

  resultCountEl.textContent = `${items.length} items`;
}

async function requestRecommendations() {
  try {
    const payload = payloadFromForm();
    const response = await postJSON("/v1/recommendations", payload);

    state.requestId = response.request_id;
    state.trackingToken = response.tracking_token;
    state.userId = payload.user.user_id;
    state.deviceId = payload.user.device_id;
    state.placement = payload.placement;

    updateMeta(response);
    renderResults(response.items);
    log(`recommendations loaded (${response.items.length} items)`);
  } catch (error) {
    clearResults();
    resultCountEl.textContent = "0 items";
    log(`recommendation failed: ${error.message}`, "error");
  }
}

async function quickSeedSessions() {
  const rounds = 20;
  log(`seed started (${rounds} sessions)`);

  for (let i = 0; i < rounds; i += 1) {
    await requestRecommendations();
    await new Promise((resolve) => setTimeout(resolve, 70));
  }

  log("seed completed");
}

function bigQueryPayloadFromForm() {
  const data = new FormData(bigQueryForm);
  const table = String(data.get("table") || "").trim();
  if (!table) {
    throw new Error("BigQuery table is required");
  }

  return {
    enabled: true,
    project: String(data.get("project") || "").trim() || null,
    table,
    user_id_column: String(data.get("user_id_column") || "user_id").trim(),
    order_id_column: String(data.get("order_id_column") || "order_id").trim(),
    sku_id_column: String(data.get("sku_id_column") || "sku_id").trim(),
    order_time_column: String(data.get("order_time_column") || "").trim() || null,
    qty_column: String(data.get("qty_column") || "").trim() || null,
    lookback_days: Number(data.get("lookback_days") || 365),
    max_rows: Number(data.get("max_rows") || 1000000),
    location: String(data.get("location") || "").trim() || null,
    auto_reload: String(data.get("auto_reload") || "true").toLowerCase() === "true",
  };
}

function updateBigQueryStatus(statusPayload) {
  bigQueryBackend.textContent = statusPayload.backend || "-";
  bigQueryLoaded.textContent = String(Boolean(statusPayload.loaded));
  bigQueryRows.textContent = String((statusPayload.status && statusPayload.status.row_count) || 0);
  bigQueryMessage.textContent = statusPayload.message || "-";
}

async function refreshBigQueryStatus() {
  try {
    const status = await getJSON("/v1/setup/bigquery/status");
    updateBigQueryStatus(status);
    log(`bigquery status: backend=${status.backend}, loaded=${status.loaded}`);
  } catch (error) {
    log(`status check failed: ${error.message}`, "error");
  }
}

async function configureBigQuery() {
  try {
    const payload = bigQueryPayloadFromForm();
    const result = await postJSON("/v1/setup/bigquery", payload);
    updateBigQueryStatus(result);
    log(`bigquery setup: ${result.message}`, result.loaded ? "ok" : "error");
  } catch (error) {
    log(`bigquery setup failed: ${error.message}`, "error");
  }
}

async function reloadBigQueryModel() {
  try {
    const result = await postJSON("/v1/setup/bigquery/reload", {});
    updateBigQueryStatus(result);
    log(`reload result: ${result.message}`, result.loaded ? "ok" : "error");
  } catch (error) {
    log(`reload failed: ${error.message}`, "error");
  }
}

async function disableBigQuery() {
  try {
    const result = await postJSON("/v1/setup/bigquery", {
      enabled: false,
      table: "placeholder.dataset.order_line",
    });
    updateBigQueryStatus(result);
    log("switched to local fallback model");
  } catch (error) {
    log(`disable failed: ${error.message}`, "error");
  }
}

form.addEventListener("submit", function (event) {
  event.preventDefault();
  requestRecommendations();
});

presetCosmetics.addEventListener("click", () => applyPreset("cosmetics"));
presetOutfit.addEventListener("click", () => applyPreset("outfit"));
presetFmcg.addEventListener("click", () => applyPreset("fmcg"));

clearLog.addEventListener("click", () => {
  logEl.textContent = "";
});

seedTraffic.addEventListener("click", () => {
  quickSeedSessions();
});

bigQueryForm.addEventListener("submit", function (event) {
  event.preventDefault();
  configureBigQuery();
});

bigQueryLoadStatusButton.addEventListener("click", () => {
  refreshBigQueryStatus();
});

bigQueryReloadButton.addEventListener("click", () => {
  reloadBigQueryModel();
});

bigQueryDisableButton.addEventListener("click", () => {
  disableBigQuery();
});

applyPreset("cosmetics");
requestRecommendations();
refreshBigQueryStatus();
