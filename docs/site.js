function fillTable(tableId, items, cells) {
  const body = document.querySelector("#" + tableId + " tbody");
  for (const item of items) {
    const row = body.insertRow();
    for (const cell of cells(item)) {
      row.insertCell().textContent = cell;
    }
  }
}

function number(n) {
  return n.toLocaleString("en-US");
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
