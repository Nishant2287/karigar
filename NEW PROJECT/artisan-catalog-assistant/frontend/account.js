const form = document.querySelector('#account-form');
const registerFields = document.querySelector('#register-fields');
const registerTab = document.querySelector('#register-tab');
const loginTab = document.querySelector('#login-tab');
const accountTitle = document.querySelector('#account-title');
const accountSubtitle = document.querySelector('#account-subtitle');
const submitText = document.querySelector('#account-submit span');
const errorLine = document.querySelector('#account-error');
const passwordHint = document.querySelector('#password-hint');
const forgotPasswordLink = document.querySelector('#forgot-password-link');
const params = new URLSearchParams(window.location.search);
const checkoutNext = params.get('next') || '';
const isCheckoutNext = /^\/shop\.html\?checkout=\d+$/.test(checkoutNext);
let mode = params.get('mode') === 'login' ? 'login' : 'register';

if (isCheckoutNext) {
  const notice = document.querySelector('#checkout-account-notice');
  notice.hidden = false;
  notice.textContent = 'Create a buyer account or sign in to continue. We’ll return you to this item to finish checkout.';
}
if (params.get('role') === 'buyer') document.querySelector('input[name="role"][value="buyer"]').checked = true;
if (params.get('role') === 'artisan') document.querySelector('input[name="role"][value="artisan"]').checked = true;
document.querySelectorAll('.role-option input').forEach((radio) => radio.addEventListener('change', () => {
  document.querySelectorAll('.role-option').forEach((item) => item.classList.toggle('selected', item.querySelector('input').checked));
  updateBusinessField();
}));

function updateBusinessField() {
  const selectedRole = document.querySelector('input[name="role"]:checked')?.value;
  document.querySelector('#business-field').hidden = selectedRole !== 'artisan' || mode === 'login';
}

registerTab.addEventListener('click', () => setMode('register'));
loginTab.addEventListener('click', () => setMode('login'));

function setMode(nextMode) {
  mode = nextMode;
  const registering = mode === 'register';
  registerFields.hidden = !registering;
  updateBusinessField();
  document.querySelector('#account-name').required = registering;
  document.querySelector('#account-password').autocomplete = registering ? 'new-password' : 'current-password';
  registerTab.classList.toggle('active', registering);
  loginTab.classList.toggle('active', !registering);
  registerTab.setAttribute('aria-selected', String(registering));
  loginTab.setAttribute('aria-selected', String(!registering));
  document.querySelector('#account-mode-label').textContent = registering ? 'JOIN THE COMMUNITY' : 'WELCOME BACK';
  accountTitle.textContent = registering ? 'Create your account' : 'Sign in to Karigar';
  accountSubtitle.textContent = registering ? 'Choose how you’d like to take part.' : 'Your maker space or buyer desk is waiting.';
  submitText.textContent = registering ? 'Create account' : 'Sign in';
  passwordHint.textContent = registering ? 'Use at least 8 characters.' : 'Enter your account password.';
  forgotPasswordLink.hidden = registering;
  errorLine.textContent = '';
}

function redirectFor(user) {
  const next = params.get('next');
  if (isCheckoutNext && user.role === 'buyer') return checkoutNext;
  if (next === '/shop.html' && user.role === 'buyer') return next;
  if (next === '/' && user.role === 'artisan') return next;
  return user.role === 'artisan' ? '/' : '/shop.html';
}

async function send(url, payload) {
  const response = await fetch(url, {
    method: 'POST', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error || 'The account service could not complete that request.');
  return result;
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = document.querySelector('#account-submit');
  const payload = {
    email: document.querySelector('#account-email').value.trim(),
    password: document.querySelector('#account-password').value,
  };
  if (mode === 'register') {
    payload.name = document.querySelector('#account-name').value.trim();
    payload.business_name = document.querySelector('#business-name').value.trim();
    payload.role = document.querySelector('input[name="role"]:checked').value;
  }
  button.disabled = true;
  submitText.textContent = mode === 'register' ? 'Creating…' : 'Signing in…';
  errorLine.textContent = '';
  try {
    const result = await send(`/api/auth/${mode}`, payload);
    if (isCheckoutNext && result.user.role !== 'buyer') {
      errorLine.textContent = 'Checkout needs a buyer account. Create one or sign in with a buyer account.';
      return;
    }
    window.location.href = redirectFor(result.user);
  } catch (error) {
    errorLine.textContent = error.message || 'Please try again.';
  } finally {
    button.disabled = false;
    submitText.textContent = mode === 'register' ? 'Create account' : 'Sign in';
  }
});

async function routeExistingSession() {
  try {
    const response = await fetch('/api/auth/me', { credentials: 'same-origin' });
    const result = await response.json();
    if (result.user) {
      if (isCheckoutNext && result.user.role !== 'buyer') return;
      window.location.replace(redirectFor(result.user));
    }
  } catch { /* A guest can still view the account form. */ }
}

setMode(mode);
routeExistingSession();
