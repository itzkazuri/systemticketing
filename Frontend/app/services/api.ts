// API Client untuk System Ticketing Frontend
// Menggunakan fetch dengan credentials: "include" untuk mengirim cookie JWT secara otomatis

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

interface RequestOptions extends Omit<RequestInit, "body"> {
  body?: any;
}

// Helper fetch request
async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const url = `${API_BASE_URL}${path}`;
  const headers = new Headers(options.headers);
  let fetchBody: BodyInit | null | undefined = undefined;

  // Jika body berupa object (bukan FormData atau string), set content-type & stringify
  if (options.body !== undefined) {
    if (options.body instanceof FormData || options.body instanceof URLSearchParams || typeof options.body === "string") {
      fetchBody = options.body;
    } else {
      headers.set("Content-Type", "application/json");
      fetchBody = JSON.stringify(options.body);
    }
  }

  const response = await fetch(url, {
    ...(options as Omit<RequestOptions, "body">),
    body: fetchBody,
    headers,
    credentials: "include", // Sangat penting untuk melampirkan cookie JWT (HttpOnly)
  });

  if (!response.ok) {
    let errorMessage = "Terjadi kesalahan server.";
    try {
      const errorData = await response.json();
      errorMessage = errorData.detail || errorMessage;
    } catch (_) {}
    throw new Error(errorMessage);
  }

  // Jika response 204 No Content, langsung return null/void
  if (response.status === 204) {
    return null as any;
  }

  return response.json();
}


// ── TYPES DEFINITIONS ──────────────────────────────────────────

export type UserRole = "admin" | "member";
export type EventStatus = "draft" | "published" | "cancelled" | "ended";
export type TicketStatus = "available" | "sold_out" | "closed";
export type OrderStatus = "pending" | "paid" | "cancelled" | "refunded";

export interface User {
  id: number;
  name: string;
  email: string;
  role: UserRole;
  avatar: string | null;
  is_active: boolean;
  created_at: string;
}

export interface EventImage {
  id: number;
  image_url: string;
  sort_order: number;
}

export interface Event {
  id: number;
  title: string;
  description: string | null;
  location: string | null;
  event_date: string;
  status: EventStatus;
  banner_url: string | null;
  created_by: number;
  created_at: string;
  updated_at: string;
  images: EventImage[];
}

export interface TicketType {
  id: number;
  event_id: number;
  name: string;
  description: string | null;
  price: number;
  quota: number;
  sold: number;
  remaining: number;
  max_per_order: number;
  status: TicketStatus;
  open_date: string | null;
  close_date: string | null;
  is_available: boolean;
  created_at: string;
}

export interface OrderItem {
  id: number;
  ticket_type_id: number;
  quantity: number;
  unit_price: number;
  ticket_code: string;
  is_used: number;
  used_at: string | null;
}

export interface Order {
  id: number;
  order_code: string;
  user_id: number;
  event_id: number;
  total_price: number;
  status: OrderStatus;
  notes: string | null;
  snap_token: string | null;
  snap_redirect_url: string | null;
  created_at: string;
  updated_at: string;
  items: OrderItem[];
}

export interface MyTicket {
  id: number;
  ticket_code: string;
  is_used: number;
  used_at: string | null;
  order_code: string;
  event_title: string;
  event_date: string;
  event_location: string | null;
  event_banner_url: string | null;
  ticket_type_name: string;
}

export interface DashboardSummary {
  total_orders: number;
  paid_orders: number;
  total_revenue: number;
  total_events: number;
  total_members: number;
}

// ── API CLIENTS ────────────────────────────────────────────────

export const api = {
  // 🔑 Auth Endpoints
  auth: {
    login: (body: { email: string; password: string }) =>
      request<{ message: string; user: User }>("/auth/login", {
        method: "POST",
        body,
      }),
    logout: () =>
      request<{ message: string }>("/auth/logout", {
        method: "POST",
      }),
    me: () => request<User>("/auth/me"),
  },

  // 🎪 Public / Member Events Endpoints
  events: {
    list: (search?: string) => {
      const params = new URLSearchParams();
      if (search) params.append("search", search);
      return request<Event[]>(`/events?${params.toString()}`);
    },
    get: (eventId: number) => request<Event>(`/events/${eventId}`),
  },

  // 🛒 Member Orders Endpoints
  orders: {
    create: (body: {
      event_id: number;
      items: { ticket_type_id: number; quantity: number }[];
      notes?: string;
    }) => request<Order>("/orders", { method: "POST", body }),
    listMyOrders: () => request<Order[]>("/orders/my-orders"),
    listMyTickets: () => request<MyTicket[]>("/orders/my-tickets"),
    getDetail: (orderId: number) => request<Order>(`/orders/${orderId}`),
  },

  // 👑 Admin - Events Management
  adminEvents: {
    list: (search?: string, status?: EventStatus) => {
      const params = new URLSearchParams();
      if (search) params.append("search", search);
      if (status) params.append("status", status);
      return request<Event[]>(`/admin/events?${params.toString()}`);
    },
    create: (body: Omit<Event, "id" | "banner_url" | "created_by" | "created_at" | "updated_at" | "images">) =>
      request<Event>("/admin/events", { method: "POST", body }),
    get: (eventId: number) => request<Event>(`/admin/events/${eventId}`),
    update: (eventId: number, body: Partial<Event>) =>
      request<Event>(`/admin/events/${eventId}`, { method: "PUT", body }),
    delete: (eventId: number) =>
      request<void>(`/admin/events/${eventId}`, { method: "DELETE" }),
    uploadBanner: (eventId: number, file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      return request<{ banner_url: string }>(`/admin/events/${eventId}/banner`, {
        method: "POST",
        body: formData,
      });
    },
    uploadImage: (eventId: number, file: File, sortOrder: number = 0) => {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("sort_order", sortOrder.toString());
      return request<{ id: number; image_url: string }>(`/admin/events/${eventId}/images`, {
        method: "POST",
        body: formData,
      });
    },
    deleteImage: (eventId: number, imageId: number) =>
      request<void>(`/admin/events/${eventId}/images/${imageId}`, { method: "DELETE" }),
  },

  // 👑 Admin - Ticket Types Management
  adminTickets: {
    listByEvent: (eventId: number) => request<TicketType[]>(`/admin/tickets/event/${eventId}`),
    create: (body: {
      event_id: number;
      name: string;
      description?: string;
      price: number;
      quota: number;
      max_per_order?: number;
      status?: TicketStatus;
      open_date?: string;
      close_date?: string;
    }) => request<TicketType>("/admin/tickets", { method: "POST", body }),
    get: (ticketId: number) => request<TicketType>(`/admin/tickets/${ticketId}`),
    update: (ticketId: number, body: Partial<TicketType>) =>
      request<TicketType>(`/admin/tickets/${ticketId}`, { method: "PUT", body }),
    delete: (ticketId: number) =>
      request<void>(`/admin/tickets/${ticketId}`, { method: "DELETE" }),
  },

  // 👑 Admin - Orders Management
  adminOrders: {
    list: (options?: { event_id?: number; status?: OrderStatus; search?: string }) => {
      const params = new URLSearchParams();
      if (options?.event_id) params.append("event_id", options.event_id.toString());
      if (options?.status) params.append("status", options.status);
      if (options?.search) params.append("search", options.search);
      return request<Order[]>(`/admin/orders?${params.toString()}`);
    },
    get: (orderId: number) => request<Order>(`/admin/orders/${orderId}`),
    updateStatus: (orderId: number, body: { status: OrderStatus; notes?: string }) =>
      request<Order>(`/admin/orders/${orderId}/status`, { method: "PUT", body }),
    checkIn: (ticketCode: string) =>
      request<{ message: string; ticket_code: string }>("/admin/orders/checkin", {
        method: "POST",
        body: { ticket_code: ticketCode },
      }),
    getSummary: () => request<DashboardSummary>("/admin/orders/stats/summary"),
  },

  // 👑 Admin - Members Management
  adminMembers: {
    list: (search?: string, isActive?: boolean) => {
      const params = new URLSearchParams();
      if (search) params.append("search", search);
      if (isActive !== undefined) params.append("is_active", String(isActive));
      return request<User[]>(`/admin/members?${params.toString()}`);
    },
    create: (body: Omit<User, "id" | "avatar" | "is_active" | "created_at"> & { password?: string }) =>
      request<User>("/admin/members", { method: "POST", body }),
    get: (userId: number) => request<User>(`/admin/members/${userId}`),
    update: (userId: number, body: Partial<User>) =>
      request<User>(`/admin/members/${userId}`, { method: "PUT", body }),
    delete: (userId: number) =>
      request<void>(`/admin/members/${userId}`, { method: "DELETE" }),
  },
};
