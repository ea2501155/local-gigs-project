const lineupRows = document.getElementById("lineup-rows");
const emptyLineupRow = document.getElementById("lineup-empty-row");
const addBand = document.getElementById("lineup-add");
const totalForms = document.getElementById("id_lineup-TOTAL_FORMS");
const maxForms = document.getElementById("id_lineup-MAX_NUM_FORMS");

function updateAddButton() {
  addBand.disabled = maxForms.value !== "" && Number(totalForms.value) >= Number(maxForms.value);
}

addBand.addEventListener("click", () => {
  const index = Number(totalForms.value);
  const row = emptyLineupRow.content.cloneNode(true);
  const band = row.querySelector("select");
  const attributes = ["name", "id", "for", "aria-describedby"];

  for (const element of row.querySelectorAll("[name], [id], [for], [aria-describedby]")) {
    for (const attribute of attributes) {
      const value = element.getAttribute(attribute);
      if (value && value.includes("__prefix__")) {
        element.setAttribute(attribute, value.replaceAll("__prefix__", String(index)));
      }
    }
  }

  lineupRows.append(row);
  totalForms.value = index + 1;
  updateAddButton();
  band.focus();
});

updateAddButton();
addBand.hidden = false;
