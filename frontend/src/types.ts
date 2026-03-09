export interface User {
  id: number;
  username: string;
  email: string;
  role: 'worker' | 'supervisor';
  full_name?: string;
}

export interface Ticket {
  id: number;
  subject: string;
  status: string;
  received_date?: string;
  created_at?: string;
  sender_name: string;
  sender_email: string;
  ai_analysis?: Record<string, unknown>;
  mailed_by?: string;
  signed_by?: string;
}

export interface TicketDetail {
  id: number;
  sender: string;
  sender_name: string;
  sender_email: string;
  recipient?: string;
  subject: string;
  body: string;
  received_date?: string;
  status: string;
  ai_analysis?: Record<string, unknown>;
  created_at?: string;
  mailed_by?: string;
  signed_by?: string;
}

export interface SimilarTicket {
  ticket_id: string;
  category: string;
  problem_description: string;
  resolution_steps: string;
  sop_link?: string;
  similarity_score: number;
}

export interface AISuggestion {
  suggestion_type: 'suggested_response' | 'escalation' | 'duplicate_query';
  suggested_response: string;
  confidence: number;
  reasoning: string;
  similar_tickets: SimilarTicket[];
  low_confidence_warning: boolean;
  match_quality: 'good' | 'moderate' | 'poor' | 'none' | 'unknown';
}

export interface TicketListResponse {
  tickets: Ticket[];
  total: number;
  limit: number;
  offset: number;
}

export interface TicketStats {
  total: number;
  by_status: Record<string, number>;
}
