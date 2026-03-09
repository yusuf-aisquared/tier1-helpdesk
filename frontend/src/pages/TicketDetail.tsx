import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import type { TicketDetail as TicketDetailType, AISuggestion } from '../types';
import {
  ArrowLeft,
  Send,
  AlertTriangle,
  Trash2,
  Sparkles,
  FileText,
  ExternalLink,
  Loader,
  CheckCircle,
  Copy
} from 'lucide-react';

const STATUS_BADGES: Record<string, { class: string; label: string }> = {
  PENDING_REVIEW: { class: 'badge-pending', label: 'Pending Review' },
  IN_PROGRESS: { class: 'badge-in-progress', label: 'In Progress' },
  RESOLVED: { class: 'badge-resolved', label: 'Resolved' },
  ESCALATED: { class: 'badge-escalated', label: 'Escalated' },
  DISMISSED: { class: 'badge-dismissed', label: 'Dismissed' },
  REJECTED: { class: 'badge-dismissed', label: 'Rejected' },
};

const SUGGESTION_TYPE_LABELS: Record<string, { label: string; color: string }> = {
  suggested_response: { label: 'Suggested Response', color: '#059669' },
  escalation: { label: 'Recommend Escalation', color: '#dc2626' },
  duplicate_query: { label: 'Similar to Previous Ticket', color: '#d97706' },
};

export function TicketDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { isSupervisor } = useAuth();

  const [ticket, setTicket] = useState<TicketDetailType | null>(null);
  const [suggestion, setSuggestion] = useState<AISuggestion | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingSuggestion, setLoadingSuggestion] = useState(false);
  const [responseText, setResponseText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [notes, setNotes] = useState('');

  useEffect(() => {
    if (!id) return;
    loadTicket();
  }, [id]);

  const loadTicket = async () => {
    if (!id) return;
    setLoading(true);
    try {
      const data = await api.getTicket(parseInt(id));
      setTicket(data);
    } catch (error) {
      console.error('Failed to load ticket:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadSuggestion = async () => {
    if (!id) return;
    setLoadingSuggestion(true);
    try {
      const data = await api.getAISuggestion(parseInt(id));
      setSuggestion(data);
      setResponseText(data.suggested_response);
    } catch (error) {
      console.error('Failed to load suggestion:', error);
    } finally {
      setLoadingSuggestion(false);
    }
  };

  const handleAction = async (action: 'send' | 'escalate' | 'dismiss') => {
    if (!id) return;
    setSubmitting(true);
    try {
      await api.respondToTicket(
        parseInt(id),
        action,
        action === 'send' ? responseText : undefined,
        action === 'escalate' ? notes : undefined
      );
      navigate('/');
    } catch (error) {
      console.error('Failed to submit response:', error);
      alert('Failed to submit response');
    } finally {
      setSubmitting(false);
    }
  };

  const copyToResponse = (text: string) => {
    setResponseText(prev => prev ? `${prev}\n\n${text}` : text);
  };

  if (loading) {
    return (
      <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--color-gray-500)' }}>
        <Loader size={32} className="spin" style={{ marginBottom: '1rem' }} />
        <div>Loading ticket...</div>
      </div>
    );
  }

  if (!ticket) {
    return (
      <div style={{ padding: '3rem', textAlign: 'center' }}>
        <div style={{ color: 'var(--color-gray-500)', marginBottom: '1rem' }}>Ticket not found</div>
        <button onClick={() => navigate('/')} className="btn btn-secondary">
          <ArrowLeft size={16} /> Back to Tickets
        </button>
      </div>
    );
  }

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: '1.5rem' }}>
        <button 
          onClick={() => navigate('/')} 
          style={{
            background: 'none',
            border: 'none',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem',
            color: 'var(--color-gray-600)',
            marginBottom: '1rem',
            cursor: 'pointer'
          }}
        >
          <ArrowLeft size={18} /> Back to Tickets
        </button>

        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, margin: 0 }}>
            {ticket.subject}
          </h1>
          <span className={`badge ${STATUS_BADGES[ticket.status]?.class || 'badge-pending'}`}>
            {STATUS_BADGES[ticket.status]?.label || ticket.status}
          </span>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 400px', gap: '1.5rem' }}>
        {/* Main Content */}
        <div>
          {/* Email Content */}
          <div className="card" style={{ marginBottom: '1.5rem' }}>
            <div style={{
              padding: '1rem 1.25rem',
              borderBottom: '1px solid var(--color-gray-200)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'flex-start'
            }}>
              <div>
                <div style={{ fontWeight: 600, marginBottom: '0.25rem' }}>
                  {ticket.sender_name}
                </div>
                <div style={{ fontSize: '0.875rem', color: 'var(--color-gray-500)' }}>
                  {ticket.sender_email}
                </div>
              </div>
              <div style={{ fontSize: '0.75rem', color: 'var(--color-gray-400)' }}>
                {ticket.received_date}
              </div>
            </div>

            <div style={{ padding: '1.25rem' }}>
              <pre style={{
                fontFamily: 'inherit',
                whiteSpace: 'pre-wrap',
                margin: 0,
                fontSize: '0.9375rem',
                lineHeight: 1.6
              }}>
                {ticket.body}
              </pre>
            </div>

            {isSupervisor && ticket.ai_analysis && (
              <div style={{
                padding: '1rem 1.25rem',
                borderTop: '1px solid var(--color-gray-200)',
                background: 'var(--color-gray-50)'
              }}>
                <div style={{ 
                  fontSize: '0.75rem', 
                  fontWeight: 600, 
                  color: 'var(--color-gray-500)',
                  marginBottom: '0.5rem',
                  textTransform: 'uppercase'
                }}>
                  AI Analysis
                </div>
                <div style={{ fontSize: '0.875rem' }}>
                  <strong>Summary:</strong> {(ticket.ai_analysis as { summary?: string })?.summary || 'N/A'}
                </div>
                <div style={{ fontSize: '0.875rem', marginTop: '0.25rem' }}>
                  <strong>Category:</strong> {(ticket.ai_analysis as { category?: string })?.category || 'N/A'}
                </div>
                <div style={{ fontSize: '0.875rem', marginTop: '0.25rem' }}>
                  <strong>Priority:</strong> {(ticket.ai_analysis as { priority?: string })?.priority || 'N/A'}
                </div>
              </div>
            )}
          </div>

          {/* Response Editor */}
          <div className="card">
            <div style={{
              padding: '1rem 1.25rem',
              borderBottom: '1px solid var(--color-gray-200)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center'
            }}>
              <h2 style={{ fontSize: '1rem', fontWeight: 600, margin: 0 }}>
                Compose Response
              </h2>
              <button
                onClick={loadSuggestion}
                disabled={loadingSuggestion}
                className="btn btn-secondary"
              >
                {loadingSuggestion ? (
                  <Loader size={16} className="spin" />
                ) : (
                  <Sparkles size={16} />
                )}
                Get AI Suggestion
              </button>
            </div>

            <div style={{ padding: '1.25rem' }}>
              <textarea
                value={responseText}
                onChange={(e) => setResponseText(e.target.value)}
                placeholder="Type your response here..."
                style={{
                  width: '100%',
                  minHeight: '200px',
                  padding: '1rem',
                  border: '1px solid var(--color-gray-300)',
                  borderRadius: '0.5rem',
                  fontSize: '0.9375rem',
                  lineHeight: 1.6,
                  resize: 'vertical'
                }}
              />

              <div style={{
                marginTop: '1rem',
                display: 'flex',
                gap: '0.75rem',
                justifyContent: 'flex-end'
              }}>
                <button
                  onClick={() => handleAction('dismiss')}
                  disabled={submitting}
                  className="btn btn-secondary"
                >
                  <Trash2 size={16} />
                  Dismiss
                </button>
                <button
                  onClick={() => handleAction('escalate')}
                  disabled={submitting}
                  className="btn btn-warning"
                >
                  <AlertTriangle size={16} />
                  Escalate
                </button>
                <button
                  onClick={() => handleAction('send')}
                  disabled={submitting || !responseText.trim()}
                  className="btn btn-success"
                >
                  <Send size={16} />
                  Send Response
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Sidebar */}
        <div>
          {/* AI Suggestion */}
          {suggestion && (
            <div className="card" style={{ marginBottom: '1.5rem' }}>
              <div style={{
                padding: '1rem 1.25rem',
                borderBottom: '1px solid var(--color-gray-200)',
                display: 'flex',
                alignItems: 'center',
                gap: '0.5rem'
              }}>
                <Sparkles size={18} color="var(--color-primary)" />
                <h3 style={{ fontSize: '0.9375rem', fontWeight: 600, margin: 0 }}>
                  AI Suggestion
                </h3>
              </div>

              <div style={{ padding: '1.25rem' }}>
                {suggestion.low_confidence_warning && (
                  <div style={{
                    background: '#fef3c7',
                    border: '1px solid #f59e0b',
                    borderRadius: '0.5rem',
                    padding: '0.75rem',
                    marginBottom: '1rem',
                    fontSize: '0.8125rem',
                    color: '#92400e',
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: '0.5rem'
                  }}>
                    <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
                    <div>
                      <strong>Low Match Quality:</strong> Similar tickets in the knowledge base have 
                      {suggestion.match_quality === 'none' ? ' no relevant matches' : ' low similarity scores'}. 
                      Review this suggestion carefully before sending.
                    </div>
                  </div>
                )}

                <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
                  <div style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '0.5rem',
                    padding: '0.375rem 0.75rem',
                    borderRadius: '9999px',
                    fontSize: '0.75rem',
                    fontWeight: 500,
                    background: SUGGESTION_TYPE_LABELS[suggestion.suggestion_type]?.color + '15',
                    color: SUGGESTION_TYPE_LABELS[suggestion.suggestion_type]?.color,
                  }}>
                    <CheckCircle size={14} />
                    {SUGGESTION_TYPE_LABELS[suggestion.suggestion_type]?.label}
                  </div>
                  <div style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    padding: '0.375rem 0.75rem',
                    borderRadius: '9999px',
                    fontSize: '0.75rem',
                    fontWeight: 500,
                    background: suggestion.match_quality === 'good' ? '#d1fae5' : 
                               suggestion.match_quality === 'moderate' ? '#dbeafe' : '#fee2e2',
                    color: suggestion.match_quality === 'good' ? '#065f46' : 
                           suggestion.match_quality === 'moderate' ? '#1e40af' : '#991b1b',
                  }}>
                    KB Match: {suggestion.match_quality}
                  </div>
                </div>

                <div style={{ 
                  fontSize: '0.875rem', 
                  color: 'var(--color-gray-600)',
                  marginBottom: '1rem'
                }}>
                  <strong>Confidence:</strong> {(suggestion.confidence * 100).toFixed(0)}%
                </div>

                <div style={{
                  background: 'var(--color-gray-50)',
                  padding: '1rem',
                  borderRadius: '0.5rem',
                  fontSize: '0.875rem',
                  marginBottom: '1rem'
                }}>
                  <div style={{ 
                    fontWeight: 500, 
                    marginBottom: '0.5rem',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center'
                  }}>
                    Suggested Response
                    <button
                      onClick={() => copyToResponse(suggestion.suggested_response)}
                      style={{
                        background: 'none',
                        border: 'none',
                        color: 'var(--color-primary)',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.25rem',
                        fontSize: '0.75rem'
                      }}
                    >
                      <Copy size={14} /> Use
                    </button>
                  </div>
                  <div style={{ color: 'var(--color-gray-700)' }}>
                    {suggestion.suggested_response}
                  </div>
                </div>

                {suggestion.reasoning && (
                  <div style={{ fontSize: '0.8125rem', color: 'var(--color-gray-500)' }}>
                    <strong>Reasoning:</strong> {suggestion.reasoning}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Similar Tickets */}
          {suggestion && suggestion.similar_tickets.length > 0 && (
            <div className="card">
              <div style={{
                padding: '1rem 1.25rem',
                borderBottom: '1px solid var(--color-gray-200)',
                display: 'flex',
                alignItems: 'center',
                gap: '0.5rem'
              }}>
                <FileText size={18} color="var(--color-gray-400)" />
                <h3 style={{ fontSize: '0.9375rem', fontWeight: 600, margin: 0 }}>
                  Similar Past Tickets
                </h3>
              </div>

              <div>
                {suggestion.similar_tickets.map((ticket, index) => (
                  <div 
                    key={index}
                    style={{
                      padding: '1rem 1.25rem',
                      borderBottom: index < suggestion.similar_tickets.length - 1 
                        ? '1px solid var(--color-gray-100)' 
                        : 'none'
                    }}
                  >
                    <div style={{ 
                      display: 'flex', 
                      justifyContent: 'space-between',
                      alignItems: 'flex-start',
                      marginBottom: '0.5rem'
                    }}>
                      <span style={{ 
                        fontSize: '0.75rem', 
                        color: 'var(--color-primary)',
                        fontWeight: 500
                      }}>
                        {ticket.ticket_id}
                      </span>
                      <span style={{
                        fontSize: '0.7rem',
                        background: 'var(--color-gray-100)',
                        padding: '0.125rem 0.5rem',
                        borderRadius: '9999px'
                      }}>
                        {(ticket.similarity_score * 100).toFixed(0)}% match
                      </span>
                    </div>

                    <div style={{ 
                      fontSize: '0.8125rem',
                      fontWeight: 500,
                      marginBottom: '0.375rem'
                    }}>
                      {ticket.problem_description}
                    </div>

                    <div style={{ 
                      fontSize: '0.75rem',
                      color: 'var(--color-gray-500)',
                      marginBottom: '0.5rem'
                    }}>
                      <strong>Resolution:</strong> {ticket.resolution_steps}
                    </div>

                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                      {ticket.sop_link && (
                        <a
                          href={ticket.sop_link}
                          target="_blank"
                          rel="noopener noreferrer"
                          style={{
                            fontSize: '0.7rem',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '0.25rem',
                            color: 'var(--color-primary)'
                          }}
                        >
                          <ExternalLink size={12} /> SOP
                        </a>
                      )}
                      <button
                        onClick={() => copyToResponse(ticket.resolution_steps)}
                        style={{
                          fontSize: '0.7rem',
                          background: 'none',
                          border: 'none',
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '0.25rem',
                          color: 'var(--color-gray-500)',
                          cursor: 'pointer'
                        }}
                      >
                        <Copy size={12} /> Use Resolution
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Escalation Notes (shown when escalating) */}
          <div className="card" style={{ marginTop: '1.5rem' }}>
            <div style={{ padding: '1rem 1.25rem', borderBottom: '1px solid var(--color-gray-200)' }}>
              <h3 style={{ fontSize: '0.9375rem', fontWeight: 600, margin: 0 }}>
                Escalation Notes
              </h3>
            </div>
            <div style={{ padding: '1.25rem' }}>
              <textarea
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Add notes for supervisor (optional)..."
                style={{
                  width: '100%',
                  minHeight: '100px',
                  padding: '0.75rem',
                  border: '1px solid var(--color-gray-300)',
                  borderRadius: '0.5rem',
                  fontSize: '0.875rem',
                  resize: 'vertical'
                }}
              />
            </div>
          </div>
        </div>
      </div>

      <style>{`
        .spin {
          animation: spin 1s linear infinite;
        }
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
}
