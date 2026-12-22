'use strict';
const form = document.querySelector('#operation-form');
const fields = document.querySelector('#sale-fields');
const button = document.querySelector('#save-operation');
function syncKind() {
  const isSale = form.elements.kind.value === 'sale';
  fields.hidden = !isSale;
  fields.disabled = !isSale;
  button.textContent = isSale ? 'Сохранить продажу' : 'Сохранить поступление';
}
form.addEventListener('change', syncKind);
syncKind();

// Preserve decimal precision; remove only redundant leading zeros.
function normalizeNumber(input) {
  if (input.type !== 'number' || input.validity.badInput || !input.value) return;
  input.value = input.value.replace(/^0+(?=\d)/, '');
}
form.addEventListener('focusout', event => normalizeNumber(event.target));
form.addEventListener('submit', () => {
  form.querySelectorAll('input[type=number]').forEach(normalizeNumber);
});
