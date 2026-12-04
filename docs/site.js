function fillTable(tableId, items, cells) {
  const body = document.querySelector("#" + tableId + " tbody");
  for (const item of items) {
    const row = body.insertRow();
    for (const cell of cells(item)) {
      row.insertCell().textContent = cell;
    }
  }
}

function fecCandidateUrl(candidateId) {
  return "https://www.fec.gov/data/candidate/" + candidateId + "/";
}

function fecLink(url) {
  const link = document.createElement("a");
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener";
  link.textContent = "FEC";
  return link;
}

function showUnavailable(tableId) {
  const table = document.getElementById(tableId);
  const row = table.querySelector("tbody").insertRow();
  const cell = row.insertCell();
  cell.colSpan = table.querySelectorAll("th").length;
  cell.textContent = "This data could not be loaded.";
}

function load(url, tableId, cells, also) {
  fetch(url)
    .then(response => {
      if (!response.ok) throw new Error(url);
      return response.json();
    })
    .then(items => {
      fillTable(tableId, items, cells);
      if (also) also(items);
    })
    .catch(() => showUnavailable(tableId));
}

function number(n) {
  return n.toLocaleString("en-US");
}

function money(cents) {
  const sign = cents < 0 ? "-" : "";
  const dollars = Math.abs(cents) / 100;
  const text = dollars.toLocaleString("en-US",
    { minimumFractionDigits: Number.isInteger(dollars) ? 0 : 2, maximumFractionDigits: 2 });
  return sign + "$" + text;
}

function moneyShort(cents) {
  const dollars = cents / 100;
  if (Math.abs(dollars) >= 1_000_000_000) {
    return (dollars < 0 ? "-$" : "$") + (Math.abs(dollars) / 1_000_000_000).toFixed(1) + "B";
  }
  if (Math.abs(dollars) >= 1_000_000) {
    return (dollars < 0 ? "-$" : "$") + (Math.abs(dollars) / 1_000_000).toFixed(1) + "M";
  }
  return money(cents);
}

function longDate(iso) {
  return new Date(iso).toLocaleDateString("en-US",
    { year: "numeric", month: "long", day: "numeric" });
}

function pill(className, text) {
  const span = document.createElement("span");
  span.className = "pill " + className;
  span.textContent = text;
  return span;
}

function appendMarks(cell, item) {
  const tookMoney = item.aipac_cents > 0 || item.udp_for_cents > 0
    || item.corporate_pac_cents > 0;
  if (item.aipac_cents > 0 || item.udp_for_cents > 0) {
    cell.append(pill("pill-aipac", "AIPAC"));
  }
  if (item.udp_against_cents > 0) {
    cell.append(pill("pill-target", "UDP TARGET"));
  }
  if (item.corporate_pac_cents > 0) cell.append(pill("pill-corp", "$$$"));
  const hasActivity = item.contributions_cents + item.ie_for_cents
    + item.ie_against_cents > 0;
  if (!tookMoney && hasActivity) cell.append(pill("pill-clean", "CLEAN"));
  if (!cell.hasChildNodes()) cell.textContent = "—";
}

const partyNames = {};
const stateNames = {};
const vocabulariesReady = fetch("vocabularies.json")
  .then(response => {
    if (!response.ok) throw new Error("vocabularies.json");
    return response.json();
  })
  .then(vocabularies => {
    for (const member of vocabularies.party) partyNames[member.code] = member.label;
    for (const member of vocabularies.state) stateNames[member.code] = member.label;
  });

const PARTY_BADGES = {
  DEM: ["D", "badge-d"],
  DFL: ["D", "badge-d"],
  REP: ["R", "badge-r"],
  IND: ["I", "badge-i"],
  LIB: ["L", "badge-l"],
  GRE: ["G", "badge-g"],
};

function prependBadge(cell, party) {
  const badge = PARTY_BADGES[party];
  if (!badge) return;
  const span = document.createElement("span");
  span.className = "party-badge " + badge[1];
  span.textContent = badge[0];
  span.title = partyNames[party] || "";
  span.setAttribute("aria-hidden", "true");
  cell.prepend(span);
}

