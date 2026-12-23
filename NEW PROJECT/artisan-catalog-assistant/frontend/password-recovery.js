const params = new URLSearchParams(window.location.search);
const token = params.get('token') || '';
const requestForm = document.querySelector('#request-reset-form');
const resetForm = document.querySelector('#reset-password-form');
const title = document.querySelector('#recovery-title');
const copy = document.querySelector('#recovery-copy');
const status = document.querySelector('#recovery-status');

if (token) {
  requestForm.hidden = true;
  resetForm.hidden = false;
  title.textContent = 'Choose a new password';
  copy.textContent = 'Your reset link expires 30 minutes after it was requested.';
}

async function send(url, body) {
  const response = await fetch(url, {
    method: 'POST', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error || 'The password service could not complete that request.');
  return result;
}

requestForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const email = document.querySelector('#recovery-email').value.trim();
  try {
    const result = await send('/api/auth/forgot-password', { email });
    status.textContent = result.message;
  } catch { status.textContent = 'Could not request a reset link right now. Please try again.'; }
});

resetForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const password = document.querySelector('#new-password').value;
  const confirmation = document.querySelector('#confirm-password').value;
  if (password !== confirmation) {
    status.textContent = 'The passwords do not match.';
    return;
  }
  try {
    await send('/api/auth/reset-password', { token, password });
    status.textContent = 'Password changed. Taking you to sign in…';
    window.setTimeout(() => { window.location.href = '/account.html?mode=login'; }, 900);
  } catch (error) { status.textContent = error.message; }
});
