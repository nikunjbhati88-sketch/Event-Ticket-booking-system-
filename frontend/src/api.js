const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

async function request(path, options = {}) {
  const token = localStorage.getItem('evently_token');
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };
  const response = await fetch(`${API_URL}${path}`, { ...options, headers });
  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { message: text };
    }
  }
  if (!response.ok) {
    throw new Error(data?.detail || data?.message || `Request failed (${response.status})`);
  }
  return data;
}

export async function getEvents() {
  return request('/events/');
}

export async function register(name, email, password) {
  return request('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ name, email, password }),
  });
}

export async function login(email, password) {
  return request('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

export async function bookEvent(eventId, tickets) {
  return request('/bookings/', {
    method: 'POST',
    body: JSON.stringify({ event_id: eventId, tickets }),
  });
}

export async function getMyBookings() {
  return request('/bookings/my');
}

export async function cancelBooking(bookingId) {
  return request(`/bookings/${bookingId}/cancel`, { method: 'POST' });
}

export async function createEvent(event) {
  return request('/events/', {
    method: 'POST',
    body: JSON.stringify(event),
  });
}
