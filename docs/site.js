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

function fecCommitteeUrl(committeeId) {
  return "https://www.fec.gov/data/committee/" + committeeId + "/";
}

function citeCell(cell, url) {
  if (!cell.textContent) return;
  const link = document.createElement("a");
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener";
  link.className = "cite";
  link.textContent = "FEC";
  cell.append(" ", link);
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

function makeSortable(tableId) {
  const table = document.getElementById(tableId);
  const body = table.querySelector("tbody");
  const headers = table.querySelectorAll("thead th");
  let sortedBy = -1;
  let ascending = true;
  headers.forEach((header, j) => {
    header.addEventListener("click", () => {
      if (!body.rows.length) return;
      const numeric = ("n" + j) in body.rows[0].dataset;
      ascending = j === sortedBy ? !ascending : !numeric;
      sortedBy = j;
      const attr = (numeric ? "n" : "c") + j;
      const rows = [...body.rows];
      rows.sort((a, b) => {
        const order = numeric
          ? Number(a.dataset[attr]) - Number(b.dataset[attr])
          : a.dataset[attr].localeCompare(b.dataset[attr]);
        return ascending ? order : -order;
      });
      for (const row of rows) body.appendChild(row);
      headers.forEach(h => h.classList.remove("sorted-asc", "sorted-desc"));
      header.classList.add(ascending ? "sorted-asc" : "sorted-desc");
    });
  });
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

function longDate(iso) {
  return new Date(iso).toLocaleDateString("en-US",
    { year: "numeric", month: "long", day: "numeric" });
}

function longTimestamp(iso) {
  return new Date(iso).toLocaleString("en-US",
    { year: "numeric", month: "long", day: "numeric",
      hour: "numeric", minute: "2-digit", second: "2-digit", timeZoneName: "short" });
}
