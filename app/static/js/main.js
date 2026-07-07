// Toggle the "partner" select fields on/off depending on whether the
// match being logged is singles or doubles. No framework needed for
// something this small.
(function () {
  var form = document.getElementById("match-form");
  if (!form) return;

  var partnerFields = form.querySelectorAll(".js-partner-field");
  var partnerSelects = form.querySelectorAll('select[id$="_player2"]');

  function setDoubles(isDoubles) {
    partnerFields.forEach(function (field) {
      field.hidden = !isDoubles;
    });
    partnerSelects.forEach(function (select) {
      select.required = isDoubles;
      if (!isDoubles) select.value = "";
    });
  }

  form.querySelectorAll('input[name="match_type"]').forEach(function (radio) {
    radio.addEventListener("change", function () {
      setDoubles(radio.value === "doubles");
    });
  });

  setDoubles(false);
})();
