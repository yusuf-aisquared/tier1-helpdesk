import { Outlet, Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { LogOut, Inbox, User, Shield } from 'lucide-react';

export function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <header style={{
        background: 'linear-gradient(135deg, #1e3a8a 0%, #1e40af 100%)',
        color: 'white',
        padding: '0.75rem 0',
        boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
      }}>
        <div className="container" style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <Link to="/" style={{ 
            display: 'flex', 
            alignItems: 'center', 
            gap: '0.75rem',
            color: 'white',
            textDecoration: 'none'
          }}>
            <Shield size={28} />
            <div>
              <h1 style={{ fontSize: '1.25rem', fontWeight: 700, margin: 0 }}>
                IPPSA Helpdesk
              </h1>
              <span style={{ fontSize: '0.75rem', opacity: 0.8 }}>
                Tier 1 Support Portal
              </span>
            </div>
          </Link>

          <nav style={{ display: 'flex', alignItems: 'center', gap: '1.5rem' }}>
            <Link to="/" style={{ 
              display: 'flex', 
              alignItems: 'center', 
              gap: '0.5rem',
              color: 'white',
              opacity: 0.9,
              textDecoration: 'none',
              fontSize: '0.875rem'
            }}>
              <Inbox size={18} />
              Tickets
            </Link>

            <div style={{ 
              display: 'flex', 
              alignItems: 'center', 
              gap: '0.75rem',
              paddingLeft: '1.5rem',
              borderLeft: '1px solid rgba(255,255,255,0.2)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <User size={18} />
                <div>
                  <div style={{ fontSize: '0.875rem', fontWeight: 500 }}>
                    {user?.full_name || user?.username}
                  </div>
                  <div style={{ 
                    fontSize: '0.7rem', 
                    opacity: 0.8,
                    textTransform: 'capitalize'
                  }}>
                    {user?.role}
                  </div>
                </div>
              </div>

              <button
                onClick={handleLogout}
                style={{
                  background: 'rgba(255,255,255,0.1)',
                  border: 'none',
                  color: 'white',
                  padding: '0.5rem',
                  borderRadius: '0.375rem',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center'
                }}
                title="Logout"
              >
                <LogOut size={18} />
              </button>
            </div>
          </nav>
        </div>
      </header>

      <main style={{ flex: 1, padding: '1.5rem 0' }}>
        <div className="container">
          <Outlet />
        </div>
      </main>

      <footer style={{
        background: 'var(--color-gray-800)',
        color: 'var(--color-gray-400)',
        padding: '1rem 0',
        fontSize: '0.75rem',
        textAlign: 'center'
      }}>
        IPPSA Helpdesk System - For Official Use Only
      </footer>
    </div>
  );
}
