import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import type { Ticket, TicketStats } from '../types';
import { 
  Mail, 
  Clock, 
  Filter, 
  RefreshCw,
  ChevronRight,
  Inbox,
  CheckCircle,
  AlertTriangle,
  XCircle
} from 'lucide-react';

const STATUS_BADGES: Record<string, { class: string; label: string }> = {
  PENDING_REVIEW: { class: 'badge-pending', label: 'Pending Review' },
  IN_PROGRESS: { class: 'badge-in-progress', label: 'In Progress' },
  RESOLVED: { class: 'badge-resolved', label: 'Resolved' },
  ESCALATED: { class: 'badge-escalated', label: 'Escalated' },
  DISMISSED: { class: 'badge-dismissed', label: 'Dismissed' },
  REJECTED: { class: 'badge-dismissed', label: 'Rejected' },
};

export function TicketList() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [stats, setStats] = useState<TicketStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const { isSupervisor } = useAuth();

  const loadTickets = async () => {
    setLoading(true);
    try {
      const [ticketData, statsData] = await Promise.all([
        api.getTickets({ status_filter: statusFilter || undefined }),
        api.getTicketStats()
      ]);
      setTickets(ticketData.tickets);
      setStats(statsData);
    } catch (error) {
      console.error('Failed to load tickets:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTickets();
  }, [statusFilter]);

  const formatDate = (dateStr?: string) => {
    if (!dateStr) return 'Unknown';
    try {
      const date = new Date(dateStr);
      return date.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    } catch {
      return dateStr;
    }
  };

  return (
    <div>
      {/* Stats Cards */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
        gap: '1rem',
        marginBottom: '1.5rem'
      }}>
        <div className="card" style={{ padding: '1.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: '0.5rem',
              background: '#dbeafe',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}>
              <Inbox size={20} color="#1e40af" />
            </div>
            <div>
              <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>{stats?.total || 0}</div>
              <div style={{ fontSize: '0.75rem', color: 'var(--color-gray-500)' }}>Total Tickets</div>
            </div>
          </div>
        </div>

        <div className="card" style={{ padding: '1.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: '0.5rem',
              background: '#fef3c7',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}>
              <Clock size={20} color="#d97706" />
            </div>
            <div>
              <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>
                {stats?.by_status?.PENDING_REVIEW || 0}
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--color-gray-500)' }}>Pending Review</div>
            </div>
          </div>
        </div>

        <div className="card" style={{ padding: '1.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: '0.5rem',
              background: '#d1fae5',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}>
              <CheckCircle size={20} color="#059669" />
            </div>
            <div>
              <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>
                {stats?.by_status?.RESOLVED || 0}
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--color-gray-500)' }}>Resolved</div>
            </div>
          </div>
        </div>

        <div className="card" style={{ padding: '1.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: '0.5rem',
              background: '#fee2e2',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}>
              <AlertTriangle size={20} color="#dc2626" />
            </div>
            <div>
              <div style={{ fontSize: '1.5rem', fontWeight: 700 }}>
                {stats?.by_status?.ESCALATED || 0}
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--color-gray-500)' }}>Escalated</div>
            </div>
          </div>
        </div>
      </div>

      {/* Filters and Actions */}
      <div className="card" style={{ marginBottom: '1rem' }}>
        <div style={{
          padding: '1rem 1.25rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          borderBottom: '1px solid var(--color-gray-200)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
            <Filter size={18} color="var(--color-gray-400)" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              style={{
                padding: '0.5rem 1rem',
                border: '1px solid var(--color-gray-300)',
                borderRadius: '0.375rem',
                fontSize: '0.875rem',
                background: 'white'
              }}
            >
              <option value="">All Statuses</option>
              <option value="PENDING_REVIEW">Pending Review</option>
              <option value="IN_PROGRESS">In Progress</option>
              <option value="RESOLVED">Resolved</option>
              <option value="ESCALATED">Escalated</option>
              <option value="DISMISSED">Dismissed</option>
            </select>
          </div>

          <button 
            onClick={loadTickets} 
            className="btn btn-secondary"
            disabled={loading}
          >
            <RefreshCw size={16} className={loading ? 'spin' : ''} />
            Refresh
          </button>
        </div>

        {/* Ticket List */}
        <div>
          {loading ? (
            <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--color-gray-500)' }}>
              Loading tickets...
            </div>
          ) : tickets.length === 0 ? (
            <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--color-gray-500)' }}>
              <XCircle size={48} style={{ marginBottom: '1rem', opacity: 0.5 }} />
              <div>No tickets found</div>
            </div>
          ) : (
            tickets.map((ticket) => (
              <Link
                key={ticket.id}
                to={`/tickets/${ticket.id}`}
                style={{
                  display: 'block',
                  padding: '1rem 1.25rem',
                  borderBottom: '1px solid var(--color-gray-100)',
                  textDecoration: 'none',
                  color: 'inherit',
                  transition: 'background 0.15s'
                }}
                onMouseEnter={(e) => e.currentTarget.style.background = 'var(--color-gray-50)'}
                onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
              >
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: '1rem' }}>
                  <div style={{
                    width: '40px',
                    height: '40px',
                    borderRadius: '50%',
                    background: 'var(--color-gray-200)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0
                  }}>
                    <Mail size={18} color="var(--color-gray-500)" />
                  </div>

                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.25rem' }}>
                      <span style={{ fontWeight: 600, fontSize: '0.9375rem' }}>
                        {ticket.subject}
                      </span>
                      <span className={`badge ${STATUS_BADGES[ticket.status]?.class || 'badge-pending'}`}>
                        {STATUS_BADGES[ticket.status]?.label || ticket.status}
                      </span>
                    </div>

                    <div style={{ 
                      fontSize: '0.8125rem', 
                      color: 'var(--color-gray-600)',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '1rem'
                    }}>
                      <span>{ticket.sender_name}</span>
                      <span style={{ color: 'var(--color-gray-400)' }}>•</span>
                      <span>{ticket.sender_email}</span>
                      {isSupervisor && ticket.ai_analysis && (
                        <>
                          <span style={{ color: 'var(--color-gray-400)' }}>•</span>
                          <span style={{ color: 'var(--color-primary)' }}>
                            {(ticket.ai_analysis as { category?: string })?.category || 'Uncategorized'}
                          </span>
                        </>
                      )}
                    </div>

                    <div style={{ 
                      fontSize: '0.75rem', 
                      color: 'var(--color-gray-400)',
                      marginTop: '0.375rem'
                    }}>
                      {formatDate(ticket.received_date || ticket.created_at?.toString())}
                    </div>
                  </div>

                  <ChevronRight size={20} color="var(--color-gray-400)" />
                </div>
              </Link>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
