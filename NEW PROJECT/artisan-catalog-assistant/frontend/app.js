const form = document.querySelector('#product-form');
const imageInput = document.querySelector('#image-input');
const uploadBox = document.querySelector('#upload-box');
const uploadEmpty = document.querySelector('#upload-empty');
const preview = document.querySelector('#photo-preview');
const photoActions = document.querySelector('#photo-actions');
const voiceButton = document.querySelector('#voice-button');
const voiceHelp = document.querySelector('#voice-help');
const statusLine = document.querySelector('#form-status');
const catalogList = document.querySelector('#catalog-list');
const workspace = document.querySelector('#workspace-grid');
const accountGate = document.querySelector('#account-gate');
const buyerGate = document.querySelector('#buyer-gate');
const ordersPanel = document.querySelector('#orders-panel');
const accountLink = document.querySelector('#account-link');
const profilePanel = document.querySelector('#profile-panel');
const profileToggle = document.querySelector('#profile-toggle');
const profileForm = document.querySelector('#artisan-profile-form');
const orderToast = document.querySelector('#order-toast');
let knownOrderIds = new Set();
let ordersLoadedOnce = false;
let photoData = '';
let currentUser = null;

const value = (selector) => document.querySelector(selector).value.trim();
const money = (amount) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(amount);

document.querySelector('#choose-image').addEventListener('click', () => imageInput.click());
imageInput.addEventListener('change', () => acceptImage(imageInput.files?.[0]));

function acceptImage(file) {
  if (!file) return;
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) return setStatus('Choose a JPG, PNG, or WebP image.');
  if (file.size > 8 * 1024 * 1024) return setStatus('Choose an image under 8 MB.');
  const reader = new FileReader();
  reader.onload = () => showPhoto(reader.result);
  reader.onerror = () => setStatus('The selected photo could not be opened.');
  reader.readAsDataURL(file);
}

function showPhoto(data) {
  photoData = data;
  preview.src = data;
  preview.hidden = false;
  uploadEmpty.hidden = true;
  photoActions.hidden = false;
  setStatus('');
}

document.querySelector('#remove-photo').addEventListener('click', () => {
  photoData = '';
  preview.removeAttribute('src');
  preview.hidden = true;
  uploadEmpty.hidden = false;
  photoActions.hidden = true;
  imageInput.value = '';
});

uploadBox.addEventListener('dragover', (event) => { event.preventDefault(); uploadBox.classList.add('dragging'); });
uploadBox.addEventListener('dragleave', () => uploadBox.classList.remove('dragging'));
uploadBox.addEventListener('drop', (event) => {
  event.preventDefault();
  uploadBox.classList.remove('dragging');
  acceptImage(event.dataTransfer.files?.[0]);
});

document.querySelector('#enhance-photo').addEventListener('click', async (event) => {
  if (!photoData) return;
  const button = event.currentTarget;
  button.disabled = true;
  button.textContent = 'Improving…';
  try {
    const image = await loadImage(photoData);
    const scale = Math.min(1, 1600 / Math.max(image.width, image.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(image.width * scale);
    canvas.height = Math.round(image.height * scale);
    const context = canvas.getContext('2d', { willReadFrequently: true });
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    const pixels = context.getImageData(0, 0, canvas.width, canvas.height);
    for (let i = 0; i < pixels.data.length; i += 4) {
      for (let channel = 0; channel < 3; channel += 1) {
        pixels.data[i + channel] = Math.max(0, Math.min(255, (pixels.data[i + channel] - 128) * 1.08 + 136));
      }
    }
    context.putImageData(pixels, 0, 0);
    showPhoto(canvas.toDataURL('image/jpeg', 0.9));
  } catch {
    setStatus('Photo adjustment failed. Please try another image.');
  } finally {
    button.disabled = false;
    button.textContent = '✦ Improve lighting';
  }
});

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = reject;
    image.src = src;
  });
}

document.querySelector('#generate-copy').addEventListener('click', async () => {
  const button = document.querySelector('#generate-copy');
  button.disabled = true;
  button.textContent = 'Drafting…';
  try {
    const result = await request('/api/generate', { method: 'POST', body: JSON.stringify(readProductFields()) });
    document.querySelector('#description-en').value = result.description_en;
    document.querySelector('#description-hi').value = result.description_hi;
    setStatus('Drafts ready. Review and edit them before saving.');
  } catch (error) { setStatus(error.message || 'Could not create descriptions.'); }
  finally { button.disabled = false; button.textContent = '✦ Draft descriptions'; }
});

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (!SpeechRecognition) {
  voiceButton.disabled = true;
  voiceHelp.textContent = 'Speech recognition is not available in this browser. You can type your description instead.';
} else {
  voiceButton.addEventListener('click', () => {
    const recognition = new SpeechRecognition();
    recognition.lang = document.querySelector('#voice-language').value;
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    recognition.onstart = () => {
      voiceButton.setAttribute('aria-pressed', 'true');
      voiceButton.innerHTML = '<span aria-hidden="true">●</span> Listening…';
      voiceHelp.textContent = 'Listening in the selected language. Speak naturally.';
    };
    recognition.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript || '';
      const details = document.querySelector('#details');
      details.value = `${details.value}${details.value ? ' ' : ''}${transcript}`.trim();
    };
    recognition.onerror = (event) => {
      voiceHelp.textContent = event.error === 'not-allowed' ? 'Allow microphone access in your browser to use voice input.' : 'Voice input stopped. You can type your description instead.';
    };
    recognition.onend = () => {
      voiceButton.setAttribute('aria-pressed', 'false');
      voiceButton.innerHTML = '<span aria-hidden="true">●</span> Speak';
      if (voiceHelp.textContent.includes('Listening')) voiceHelp.textContent = 'Voice input uses your browser’s speech recognition when available.';
    };
    try { recognition.start(); } catch { voiceHelp.textContent = 'Voice input is already active. Try again in a moment.'; }
  });
}

function readProductFields() {
  return {
    name: value('#name'), artisan: value('#artisan'), category: value('#category'),
    material: value('#material'), technique: value('#technique'),
    intended_use: value('#intended-use'), details: value('#details'),
  };
}

function updateEstimate() {
  const materials = Number(document.querySelector('#material-cost').value || 0);
  const labor = Number(document.querySelector('#labor-cost').value || 0);
  const margin = Number(document.querySelector('#margin').value || 0);
  const estimate = document.querySelector('#price-estimate');
  if (materials + labor <= 0) estimate.textContent = 'Add costs to estimate';
  else estimate.textContent = money((materials + labor) * (1 + margin / 100));
}
['#material-cost', '#labor-cost', '#margin'].forEach((selector) => document.querySelector(selector).addEventListener('input', updateEstimate));
document.querySelector('#use-estimate').addEventListener('click', () => {
  const text = document.querySelector('#price-estimate').textContent;
  const parsed = Number(text.replace(/[^\d.]/g, ''));
  if (parsed > 0) document.querySelector('#listing-price').value = parsed.toFixed(2);
  else setStatus('Enter material or labor costs first to calculate an estimate.');
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = document.querySelector('#save-product');
  const fields = readProductFields();
  const listingPrice = Number(document.querySelector('#listing-price').value || 0);
  if (!fields.name) return setStatus('Add a product name before saving.');
  if (listingPrice <= 0) return setStatus('Set a selling price so buyers know what the product costs.');
  button.disabled = true;
  button.querySelector('span').textContent = 'Publishing…';
  try {
    const product = await request('/api/products', {
      method: 'POST',
      body: JSON.stringify({
        ...fields,
        description_en: value('#description-en'),
        description_hi: value('#description-hi'),
        material_cost: document.querySelector('#material-cost').value,
        labor_cost: document.querySelector('#labor-cost').value,
        margin_percent: document.querySelector('#margin').value,
        listing_price: listingPrice,
        image_data_url: photoData,
      }),
    });
    addProductCard(product, true);
    updateCount();
    form.reset();
    document.querySelector('#category').value = 'Textiles & weaving';
    document.querySelector('#margin').value = '20';
    document.querySelector('#remove-photo').click();
    updateEstimate();
    setStatus('Product published to the buyer marketplace.');
  } catch (error) { setStatus(error.message || 'Could not publish this product.'); }
  finally {
    button.disabled = false;
    button.querySelector('span').textContent = 'Publish product';
  }
});

async function request(url, options = {}) {
  const response = await fetch(url, { ...options, credentials: 'same-origin', headers: { 'Content-Type': 'application/json', ...(options.headers || {}) } });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error || 'The local service could not complete that request.');
  return result;
}

function setStatus(message) { if (statusLine) statusLine.textContent = message; }

profileToggle.addEventListener('click', () => { profilePanel.hidden = !profilePanel.hidden; });
document.querySelector('#profile-close').addEventListener('click', () => { profilePanel.hidden = true; });
document.querySelector('#dismiss-order-toast').addEventListener('click', () => { orderToast.hidden = true; });
document.querySelector('#view-new-order').addEventListener('click', () => { orderToast.hidden = true; });
profileForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = document.querySelector('#save-profile');
  const status = document.querySelector('#profile-status');
  button.disabled = true;
  button.querySelector('span').textContent = 'Saving…';
  status.textContent = '';
  try {
    const result = await request('/api/account/profile', {
      method: 'POST',
      body: JSON.stringify({
        name: document.querySelector('#profile-name').value.trim(),
        business_name: document.querySelector('#profile-business-name').value.trim(),
        location: document.querySelector('#profile-location').value.trim(),
        phone: document.querySelector('#profile-phone').value.trim(),
        bio: document.querySelector('#profile-bio').value.trim(),
      }),
    });
    currentUser = result.user;
    document.querySelector('#session-label').replaceChildren(document.createElement('i'), document.createTextNode(`${currentUser.business_name || currentUser.name} · artisan`));
    document.querySelector('#artisan').value = currentUser.business_name || currentUser.name;
    status.textContent = 'Your artisan details are saved.';
  } catch (error) {
    status.textContent = error.message || 'Your details could not be saved.';
  } finally {
    button.disabled = false;
    button.querySelector('span').textContent = 'Save artisan details';
  }
});

function addProductCard(product, prepend = false) {
  const empty = catalogList.querySelector('.empty-catalog');
  if (empty) empty.remove();
  const card = document.createElement('article');
  card.className = 'product-card';
  card.dataset.productId = product.id;
  if (product.image_url) {
    const image = document.createElement('img'); image.src = product.image_url; image.alt = product.name; card.append(image);
  } else {
    const image = document.createElement('div'); image.className = 'product-placeholder'; image.setAttribute('aria-hidden', 'true'); image.textContent = '✧'; card.append(image);
  }
  const copy = document.createElement('div'); copy.className = 'product-copy';
  const category = document.createElement('span'); category.className = 'product-category'; category.textContent = product.category || 'Handmade';
  const title = document.createElement('h3'); title.textContent = product.name;
  const artisan = document.createElement('p'); artisan.textContent = product.artisan_name || product.artisan || 'Made with care';
  const price = document.createElement('div'); price.className = 'product-price'; price.textContent = product.listing_price > 0 ? `Listed at ${money(product.listing_price)}` : 'Price not set';
  copy.append(category, title, artisan, price);
  const remove = document.createElement('button'); remove.className = 'delete-button'; remove.type = 'button';
  remove.setAttribute('aria-label', `Remove ${product.name} from your website`); remove.textContent = 'Remove';
  remove.addEventListener('click', async () => {
    if (!window.confirm(`Remove “${product.name}” from your catalog?`)) return;
    try {
      await request(`/api/products/${product.id}`, { method: 'DELETE' });
      card.remove(); updateCount(); if (!catalogList.querySelector('.product-card')) showEmptyCatalog();
    } catch (error) { setStatus(error.message || 'Could not remove this listing.'); }
  });
  card.append(copy, remove);
  if (prepend) catalogList.prepend(card); else catalogList.append(card);
}

function showEmptyCatalog() {
  const empty = document.createElement('div'); empty.className = 'empty-catalog';
  const symbol = document.createElement('span'); symbol.setAttribute('aria-hidden', 'true'); symbol.textContent = '✧';
  const title = document.createElement('strong'); title.textContent = 'Your catalog starts here';
  const copy = document.createElement('p'); copy.textContent = 'Publish a product and buyers can discover it in the marketplace.';
  empty.append(symbol, title, copy); catalogList.append(empty);
}

function updateCount() { document.querySelector('#product-count').textContent = catalogList.querySelectorAll('.product-card').length; }

function addOrderCard(order) {
  const card = document.createElement('article'); card.className = 'order-card';
  const meta = document.createElement('div'); meta.className = 'order-meta';
  const ref = document.createElement('strong'); ref.textContent = `Order #${order.id}`;
  const status = document.createElement('span'); status.textContent = order.order_status;
  meta.append(ref, status);
  const details = document.createElement('p'); details.textContent = `${order.product_name} · Qty ${order.quantity} · ${money(order.total)}`;
  const buyer = document.createElement('p'); buyer.textContent = `Buyer: ${order.buyer_name} (${order.billing_email})`;
  const phone = document.createElement('p'); phone.textContent = `Phone: ${order.buyer_phone || 'Not provided'}`;
  const shipping = document.createElement('p'); shipping.textContent = `Ship to: ${order.shipping_address}, ${order.city} ${order.postal_code}`;
  const payment = document.createElement('small'); payment.textContent = `${order.payment_method} · ${order.payment_status}`;
  card.append(meta, details, buyer, phone, shipping, payment); document.querySelector('#orders-list').append(card);
}

async function initialize() {
  try {
    const auth = await request('/api/auth/me');
    currentUser = auth.user;
  } catch { currentUser = null; }
  if (!currentUser) {
    accountGate.hidden = false;
    workspace.hidden = true;
    accountLink.textContent = 'Sign in';
    return;
  }
  accountLink.textContent = 'Sign out';
  accountLink.href = '#sign-out';
  accountLink.addEventListener('click', async (event) => {
    event.preventDefault();
    await request('/api/auth/logout', { method: 'POST', body: '{}' });
    window.location.href = '/account.html';
  });
  const sessionLabel = document.querySelector('#session-label');
  const sessionDot = document.createElement('i');
  sessionLabel.replaceChildren(sessionDot, document.createTextNode(`${currentUser.business_name || currentUser.name} · ${currentUser.role}`));
  if (currentUser.role === 'buyer') {
    buyerGate.hidden = false;
    workspace.hidden = true;
    return;
  }
  document.querySelector('#artisan').value = currentUser.business_name || currentUser.name;
  profileToggle.hidden = false;
  document.querySelector('#profile-name').value = currentUser.name || '';
  document.querySelector('#profile-business-name').value = currentUser.business_name || '';
  document.querySelector('#profile-location').value = currentUser.location || '';
  document.querySelector('#profile-phone').value = currentUser.phone || '';
  document.querySelector('#profile-bio').value = currentUser.bio || '';
  document.querySelector('#profile-email').textContent = currentUser.email || '';
  workspace.hidden = false;
  ordersPanel.hidden = false;
  await Promise.all([loadProducts(), loadOrders()]);
  window.setInterval(() => { if (!document.hidden) loadOrders(true); }, 10000);
}

async function loadProducts() {
  try {
    const products = await request('/api/products?mine=1');
    catalogList.replaceChildren();
    if (!products.length) showEmptyCatalog(); else products.forEach((product) => addProductCard(product));
    updateCount();
  } catch (error) { setStatus(error.message || 'Your catalog could not be loaded.'); }
}

function showOrderNotification(order) {
  const message = document.querySelector('#order-toast-message');
  message.textContent = `“${order.product_name}” was ordered by ${order.buyer_name}.`;
  orderToast.hidden = false;
}

async function loadOrders(notifyNewOrders = false) {
  try {
    const orders = await request('/api/orders');
    const newOrders = orders.filter((order) => !knownOrderIds.has(Number(order.id)));
    if (ordersLoadedOnce && notifyNewOrders && newOrders.length) showOrderNotification(newOrders[0]);
    orders.forEach((order) => knownOrderIds.add(Number(order.id)));
    ordersLoadedOnce = true;
    const list = document.querySelector('#orders-list');
    list.replaceChildren();
    document.querySelector('#order-count').textContent = orders.length;
    if (!orders.length) {
      const empty = document.createElement('p'); empty.className = 'orders-empty';
      empty.textContent = 'No demo orders yet. Published products will appear in the buyer marketplace.'; list.append(empty);
      return;
    }
    orders.forEach(addOrderCard);
  } catch { document.querySelector('#orders-list').textContent = 'Orders could not be loaded.'; }
}

initialize();
