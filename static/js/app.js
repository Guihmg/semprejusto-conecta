'use strict';
document.querySelectorAll('.form-field').forEach((wrapper) => {
  const input = wrapper.querySelector('input, select, textarea');
  if (!input) return;
  const descriptions = [...wrapper.querySelectorAll('.field-help, .field-errors')].map((el) => el.id).filter(Boolean);
  if (descriptions.length) input.setAttribute('aria-describedby', descriptions.join(' '));
  if (wrapper.classList.contains('field-invalid')) input.setAttribute('aria-invalid', 'true');
});
const teamForm = document.querySelector('#team-form');
if (teamForm) {
  const count = document.querySelector('#selected-count');
  teamForm.addEventListener('change', () => { count.textContent = teamForm.querySelectorAll('input[name="volunteers"]:checked').length; });
}
