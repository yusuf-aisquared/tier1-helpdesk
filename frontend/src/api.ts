import type { User, TicketDetail, TicketListResponse, AISuggestion, TicketStats } from './types';

const API_BASE = '/api';

class ApiClient {
  private token: string | null = null;

  setToken(token: string | null) {
    this.token = token;
    if (token) {
      localStorage.setItem('token', token);
    } else {
      localStorage.removeItem('token');
    }
  }

  getToken(): string | null {
    if (!this.token) {
      this.token = localStorage.getItem('token');
    }
    return this.token;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...options.headers as Record<string, string>,
    };

    const token = this.getToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      if (response.status === 401) {
        this.setToken(null);
        window.location.href = '/login';
      }
      const error = await response.json().catch(() => ({ detail: 'Request failed' }));
      throw new Error(error.detail || 'Request failed');
    }

    return response.json();
  }

  async login(username: string, password: string): Promise<{ access_token: string }> {
    const response = await this.request<{ access_token: string }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    this.setToken(response.access_token);
    return response;
  }

  logout() {
    this.setToken(null);
  }

  async getCurrentUser(): Promise<User> {
    return this.request<User>('/me');
  }

  async getTickets(params?: {
    status_filter?: string;
    limit?: number;
    offset?: number;
  }): Promise<TicketListResponse> {
    const searchParams = new URLSearchParams();
    if (params?.status_filter) searchParams.set('status_filter', params.status_filter);
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.offset) searchParams.set('offset', params.offset.toString());
    
    const query = searchParams.toString();
    return this.request<TicketListResponse>(`/tickets/${query ? `?${query}` : ''}`);
  }

  async getTicket(id: number): Promise<TicketDetail> {
    return this.request<TicketDetail>(`/tickets/${id}`);
  }

  async getAISuggestion(ticketId: number): Promise<AISuggestion> {
    return this.request<AISuggestion>(`/tickets/${ticketId}/suggestion`);
  }

  async respondToTicket(
    ticketId: number,
    action: 'send' | 'escalate' | 'dismiss',
    responseText?: string,
    notes?: string
  ): Promise<{ success: boolean; message: string }> {
    return this.request(`/tickets/${ticketId}/respond`, {
      method: 'POST',
      body: JSON.stringify({
        email_id: ticketId,
        action,
        response_text: responseText,
        notes,
      }),
    });
  }

  async updateTicketStatus(
    ticketId: number,
    status: string
  ): Promise<{ success: boolean }> {
    return this.request(`/tickets/${ticketId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
  }

  async getTicketStats(): Promise<TicketStats> {
    return this.request<TicketStats>('/tickets/stats/summary');
  }
}

export const api = new ApiClient();
