const productGrid = document.querySelector('#market-products');
const searchInput = document.querySelector('#product-search');
const categoryFilter = document.querySelector('#category-filter');
const emptyPanel = document.querySelector('#market-empty');
const checkoutDialog = document.querySelector('#checkout-dialog');
const receiptDialog = document.querySelector('#receipt-dialog');
const checkoutForm = document.querySelector('#checkout-form');
const checkoutError = document.querySelector('#checkout-error');
const checkoutTotal = document.querySelector('#checkout-total');
const buyerOrderList = document.querySelector('#buyer-orders-list');
let products = [];
let selectedProduct = null;
let currentUser = null;

const money = (amount) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(amount);

async function request(url, options = {}) {
  const response = await fetch(url, { ...options, credentials: 'same-origin', headers: { 'Content-Type': 'application/json', ...(options.headers || {}) } });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error || 'The marketplace could not complete that request.');
  return result;
}

function makeProductCard(product) {
  const card = document.createElement('article'); card.className = 'market-card';
  const photoWrap = document.createElement('div'); photoWrap.className = 'market-photo-wrap';
  if (product.image_url) {
    const image = document.createElement('img'); image.className = 'market-image'; image.src = product.image_url; image.alt = product.name; photoWrap.append(image);
  } else {
    const placeholder = document.createElement('div'); placeholder.className = 'market-image market-image-placeholder'; placeholder.setAttribute('aria-hidden', 'true'); placeholder.textContent = '✧'; photoWrap.append(placeholder);
  }
  const category = document.createElement('span'); category.className = 'market-category'; category.textContent = product.category || 'Handmade'; photoWrap.append(category);
  const body = document.createElement('div'); body.className = 'market-card-body';
  const maker = document.createElement('p'); maker.className = 'market-maker'; maker.textContent = `MADE BY ${product.artisan_name || product.artisan || 'AN INDEPENDENT ARTISAN'}`;
  const title = document.createElement('h3'); title.textContent = product.name;
  const description = document.createElement('p'); description.className = 'market-description'; description.textContent = product.description_en || product.details || [product.material, product.technique, product.intended_use].filter(Boolean).join(' · ') || 'A thoughtful piece, made by hand.';
  const footer = document.createElement('div'); footer.className = 'market-buy-row';
  const price = document.createElement('strong'); price.className = 'market-price'; price.textContent = money(product.listing_price);
  const buy = document.createElement('button'); buy.className = 'market-buy'; buy.type = 'button'; buy.textContent = 'Order this piece';
  buy.addEventListener('click', () => beginCheckout(product));
  footer.append(price, buy); body.append(maker, title, description, footer); card.append(photoWrap, body);
  return card;
}

function renderProducts() {
  const query = searchInput.value.trim().toLowerCase();
  const category = categoryFilter.value;
  const filtered = products.filter((product) => {
    const text = [product.name, product.artisan_name, product.category, product.material, product.description_en].join(' ').toLowerCase();
    return (!query || text.includes(query)) && (category === 'all' || product.category === category);
  });
  productGrid.replaceChildren();
  emptyPanel.hidden = products.length === 0 || filtered.length > 0;
  if (!products.length) {
    productGrid.hidden = true;
    emptyPanel.hidden = false;
    return;
  }
  productGrid.hidden = false;
  if (!filtered.length) {
    const message = document.createElement('div'); message.className = 'market-loading'; message.textContent = 'No pieces match that search. Try another word or craft type.'; productGrid.append(message); return;
  }
  filtered.forEach((product, index) => {
    const card = makeProductCard(product);
    card.style.setProperty('--card-index', Math.min(index, 6));
    productGrid.append(card);
  });
  document.querySelector('#market-summary').textContent = `${filtered.length} handmade ${filtered.length === 1 ? 'piece' : 'pieces'} from independent artisans.`;
}

function fillCategoryOptions() {
  const categories = [...new Set(products.map((product) => product.category).filter(Boolean))].sort();
  categories.forEach((category) => {
    const option = document.createElement('option'); option.value = category; option.textContent = category; categoryFilter.append(option);
  });
}

searchInput.addEventListener('input', renderProducts);
categoryFilter.addEventListener('change', renderProducts);

async function initialize() {
  try {
    const [auth, catalogue] = await Promise.all([request('/api/auth/me'), request('/api/products')]);
    currentUser = auth.user;
    products = catalogue.filter((product) => Number(product.listing_price) > 0);
    fillCategoryOptions(); renderProducts();
  } catch {
    productGrid.textContent = 'The marketplace could not be loaded. Please refresh in a moment.';
  }
  const accountLink = document.querySelector('#shop-account');
  if (currentUser) {
    accountLink.textContent = 'Sign out';
    accountLink.href = '#sign-out';
    accountLink.addEventListener('click', async (event) => {
      event.preventDefault(); await request('/api/auth/logout', { method: 'POST', body: '{}' }); window.location.reload();
    });
    if (currentUser.role === 'buyer') {
      document.querySelector('#orders-anchor').hidden = false;
      document.querySelector('#buyer-orders').hidden = false;
      await loadBuyerOrders();
      const pendingId = new URLSearchParams(window.location.search).get('checkout');
      if (/^\d+$/.test(pendingId || '')) {
        const pendingProduct = products.find((product) => Number(product.id) === Number(pendingId));
        window.history.replaceState({}, '', '/shop.html');
        if (pendingProduct) beginCheckout(pendingProduct);
      }
    }
  }
}

function checkoutAccountUrl(product) {
  const next = encodeURIComponent(`/shop.html?checkout=${Number(product.id)}`);
  return `/account.html?role=buyer&next=${next}`;
}

async function beginCheckout(product) {
  if (!currentUser) {
    window.location.href = checkoutAccountUrl(product);
    return;
  }
  if (currentUser.role !== 'buyer') {
    if (!window.confirm('Checkout needs a buyer account. Sign out of this artisan account and continue to buyer sign-in or account creation?')) return;
    try {
      await request('/api/auth/logout', { method: 'POST', body: '{}' });
      window.location.href = checkoutAccountUrl(product);
    } catch (error) { window.alert(error.message || 'Could not switch to buyer checkout.'); }
    return;
  }
  selectedProduct = product;
  document.querySelector('#checkout-product').replaceChildren();
  const info = document.createElement('div');
  const name = document.createElement('strong'); name.textContent = product.name;
  const maker = document.createElement('span'); maker.textContent = `By ${product.artisan_name || product.artisan || 'Independent artisan'}`;
  info.append(name, maker);
  const price = document.createElement('b'); price.textContent = money(product.listing_price);
  document.querySelector('#checkout-product').append(info, price);
  document.querySelector('#shipping-name').value = currentUser.name;
  document.querySelector('#billing-email').value = currentUser.email;
  document.querySelector('#buyer-phone').value = '';
  document.querySelector('#order-quantity').value = '1';
  updateTotal(); checkoutError.textContent = '';
  checkoutDialog.showModal();
}

function updateTotal() {
  if (!selectedProduct) return;
  const quantity = Number(document.querySelector('#order-quantity').value || 1);
  checkoutTotal.textContent = money(selectedProduct.listing_price * quantity);
}
document.querySelector('#order-quantity').addEventListener('change', updateTotal);
document.querySelector('#close-checkout').addEventListener('click', () => checkoutDialog.close());
checkoutDialog.addEventListener('click', (event) => { if (event.target === checkoutDialog) checkoutDialog.close(); });

checkoutForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (!selectedProduct) return;
  const button = document.querySelector('#place-order');
  button.disabled = true; button.querySelector('span').textContent = 'Placing demo order…'; checkoutError.textContent = '';
  const payload = {
    product_id: selectedProduct.id,
    quantity: Number(document.querySelector('#order-quantity').value),
    buyer_name: document.querySelector('#shipping-name').value.trim(),
    billing_email: document.querySelector('#billing-email').value.trim(),
    buyer_phone: document.querySelector('#buyer-phone').value.trim(),
    shipping_address: document.querySelector('#shipping-address').value.trim(),
    city: document.querySelector('#shipping-city').value.trim(),
    postal_code: document.querySelector('#shipping-postal').value.trim(),
    payment_method: document.querySelector('input[name="payment_method"]:checked').value,
  };
  try {
    const order = await request('/api/orders', { method: 'POST', body: JSON.stringify(payload) });
    checkoutDialog.close(); renderReceipt(order); receiptDialog.showModal();
    await loadBuyerOrders();
  } catch (error) { checkoutError.textContent = error.message || 'Could not place this demo order.'; }
  finally { button.disabled = false; button.querySelector('span').textContent = 'Place demo order'; }
});

function renderReceipt(order) {
  const details = document.querySelector('#receipt-details'); details.replaceChildren();
  const rows = [
    ['Receipt', `KAR-${String(order.id).padStart(5, '0')}`],
    ['Item', `${order.product_name} × ${order.quantity}`],
    ['Maker', order.artisan_name || 'Independent artisan'],
    ['Buyer', `${order.buyer_name} · ${order.billing_email}`],
    ['Phone', order.buyer_phone],
    ['Ship to', `${order.shipping_address}, ${order.city} ${order.postal_code}`],
    ['Demo payment', order.payment_method],
    ['Payment status', 'Not processed · demo only'],
    ['Total', money(order.total)],
  ];
  rows.forEach(([label, content]) => {
    const row = document.createElement('div'); row.className = 'receipt-row';
    const key = document.createElement('span'); key.textContent = label;
    const val = document.createElement('strong'); val.textContent = content;
    row.append(key, val); details.append(row);
  });
}

document.querySelector('#print-receipt').addEventListener('click', () => window.print());
document.querySelector('#close-receipt').addEventListener('click', () => receiptDialog.close());

async function loadBuyerOrders() {
  try {
    const orders = await request('/api/orders');
    document.querySelector('#buyer-order-count').textContent = orders.length;
    document.querySelector('#buyer-order-count-panel').textContent = orders.length;
    buyerOrderList.replaceChildren();
    if (!orders.length) {
      const empty = document.createElement('p'); empty.className = 'orders-empty'; empty.textContent = 'Your demo orders will appear here.'; buyerOrderList.append(empty); return;
    }
    orders.forEach((order) => {
      const card = document.createElement('article'); card.className = 'order-card';
      const meta = document.createElement('div'); meta.className = 'order-meta';
      const ref = document.createElement('strong'); ref.textContent = `Order #${order.id}`;
      const status = document.createElement('span'); status.textContent = order.order_status;
      const summary = document.createElement('p'); summary.textContent = `${order.product_name} × ${order.quantity} · ${money(order.total)}`;
      const delivery = document.createElement('p'); delivery.textContent = `Deliver to: ${order.shipping_address}, ${order.city} ${order.postal_code}`;
      const pay = document.createElement('small'); pay.textContent = `${order.payment_method} · ${order.payment_status}`;
      meta.append(ref, status); card.append(meta, summary, delivery, pay); buyerOrderList.append(card);
    });
  } catch { buyerOrderList.textContent = 'Orders could not be loaded.'; }
}

initialize();
