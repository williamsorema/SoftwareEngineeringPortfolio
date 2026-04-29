import './ChatHistoryDrawer.css';
import {
  ADSIconButton,
  ADSButton,
  Divider,
} from '@sscatlas/atlas-design-system-react';
import { useEffect, useState } from 'react';
import ReactDOM from 'react-dom'; // Needed for portal
import { useAuth } from '../../../../context/AuthContext';
import { useChat } from '../../../../context/ChatContext';
import { renameSession, deleteSession } from '../../../../api/chat';

import closeDrawerButton from '../../../../assets/images/chat_history_drawer/close_drawer.svg';
import listItemIcon from '../../../../assets/images/chat_history_drawer/three_dots.svg';

interface ChatSession {
  SessionID: string;
  Title: string;
  CreatedAt: string;
  UpdatedAt: string;
}

interface ChatHistoryDrawerProp {
  toggleDrawer: () => void;
  chatSessions: ChatSession[];
  chatSessionsLoading: boolean;
}

function ChatHistoryDrawer({
  toggleDrawer,
  chatSessions,
  chatSessionsLoading,
}: ChatHistoryDrawerProp) {
  const { user } = useAuth();
  const {
    setChatSessionId,
    setCurrentStep,
    setIsPendingSession,
    loadChatSessions,
    chatSessionId,
  } = useChat();

  const [openMenuSessionId, setOpenMenuSessionId] = useState<string | null>(null);
  const [renameSessionId, setRenameSessionId] = useState<string | null>(null);
  const [newTitle, setNewTitle] = useState('');

  // ✅ State for custom delete modal
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [sessionToDelete, setSessionToDelete] = useState<string | null>(null);

  const handleSessionClick = (sessionId: string) => {
    if (renameSessionId) return;
    setChatSessionId(sessionId);
    setIsPendingSession(false);
    toggleDrawer();
  };

  const handleThreeDotsClick = (sessionId: string, event: React.MouseEvent) => {
    event.stopPropagation();
    setOpenMenuSessionId(openMenuSessionId === sessionId ? null : sessionId);
  };

  const handleRenameClick = (sessionId: string, currentTitle: string) => {
    setRenameSessionId(sessionId);
    setNewTitle(currentTitle || 'New Chat');
    setOpenMenuSessionId(null);
  };

  const handleRenameSubmit = async () => {
    if (!renameSessionId || !newTitle.trim()) return;
    try {
      await renameSession(renameSessionId, newTitle.trim(), user?.UserID);
      if (user?.UserID) await loadChatSessions(user.UserID);
      setRenameSessionId(null);
      setNewTitle('');
    } catch (error) {
      console.error('Error renaming session:', error);
      alert('Failed to rename session. Please try again.');
    }
  };

  const handleRenameCancel = () => {
    setRenameSessionId(null);
    setNewTitle('');
  };

  const handleDeleteClick = (sessionId: string) => {
    setSessionToDelete(sessionId);
    setShowDeleteModal(true);
  };

  const handleConfirmDelete = async () => {
    if (!sessionToDelete) return;
    try {
      await deleteSession(sessionToDelete, user?.UserID);
      if (sessionToDelete === chatSessionId) {
        setChatSessionId(null);
      }
      if (user?.UserID) {
        await loadChatSessions(user.UserID);
      }
    } catch (error) {
      console.error('Error deleting session:', error);
      alert('Failed to delete session. Please try again.');
    }
    setShowDeleteModal(false);
    setSessionToDelete(null);
  };

  const handleCancelDelete = () => {
    setShowDeleteModal(false);
    setSessionToDelete(null);
  };

  const handleShareClick = (sessionId: string) => {
    console.log('Share clicked for session:', sessionId);
    setOpenMenuSessionId(null);
    alert('Share functionality coming soon!');
  };

  const handleSaveToLibraryClick = (sessionId: string) => {
    console.log('Save to My Library clicked for session:', sessionId);
    setOpenMenuSessionId(null);
    alert('Save to My Library functionality coming soon!');
  };

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        renameSessionId &&
        (event.target as Element)?.closest('.rename-input-container')
      ) {
        return;
      }
      setOpenMenuSessionId(null);
      if (
        renameSessionId &&
        !(event.target as Element)?.closest('.rename-input-container')
      ) {
        handleRenameCancel();
      }
    };
    if (openMenuSessionId || renameSessionId) {
      document.addEventListener('click', handleClickOutside);
    }
    return () => {
      document.removeEventListener('click', handleClickOutside);
    };
  }, [openMenuSessionId, renameSessionId]);

  const truncateTitle = (title: string, maxLength = 30) =>
    title.length <= maxLength ? title : `${title.substring(0, maxLength)}...`;

  const groupSessionsByLastUpdate = (sessions: any[]) => {
    const today = new Date();
    const groups: { [key: string]: any[] } = {
      Today: [],
      'Last 7 Days': [],
      'Last 30 Days': [],
    };
    sessions.forEach((session) => {
      const lastActivityDate = new Date(session.UpdatedAt.replace(' ', 'T'));
      const diffTime = today.getTime() - lastActivityDate.getTime();
      const diffDays = diffTime / (1000 * 60 * 60 * 24);
      if (diffDays < 1) {
        groups['Today'].push(session);
      } else if (diffDays < 7) {
        groups['Last 7 Days'].push(session);
      } else if (diffDays < 30) {
        groups['Last 30 Days'].push(session);
      } else {
        const label = lastActivityDate.toLocaleString('default', {
          month: 'long',
          year: 'numeric',
        });
        if (!groups[label]) groups[label] = [];
        groups[label].push(session);
      }
    });
    return groups;
  };

  const groupedSessions = groupSessionsByLastUpdate(chatSessions);

  return (
    <>
      <div className="chat-history-drawer">
        <div className="chat-history-drawer-header elevation-200">
          <p className="chat-history-drawer-header-title title-medium">
            My Chat History
          </p>
          <ADSButton>
            <img
              src={closeDrawerButton}
              className="chat-history-drawer-icon"
              onClick={toggleDrawer}
              alt="Close Drawer"
            />
          </ADSButton>
        </div>

        <div className="chat-history-drawer-bottom">
          <input
            type="text"
            className="chat-history-drawer-search-bar body-medium"
            placeholder="Search chat history"
          ></input>

          {chatSessionsLoading ? (
            <div className="chat-history-drawer-loading">
              <p className="title-small">Loading chat history...</p>
            </div>
          ) : (
            Object.entries(groupedSessions).map(([label, sessions]) => (
              <div
                key={label}
                className="chat-history-drawer-date-list-container title-small"
              >
                <p className="chat-history-drawer-date-list-time">{label}</p>
                {sessions.map((session, index) => (
                  <div
                    key={index}
                    className={`chat-history-drawer-date-list-item-container${
                      session.SessionID === chatSessionId ? ' selected' : ''
                    }`}
                  >
                    <div
                      className="chat-history-drawer-date-list-item"
                      onClick={() => handleSessionClick(session.SessionID)}
                      style={{
                        cursor: renameSessionId ? 'default' : 'pointer',
                        opacity:
                          renameSessionId && renameSessionId !== session.SessionID
                            ? 0.5
                            : 1,
                      }}
                    >
                      {renameSessionId === session.SessionID ? (
                        <div className="rename-input-wrapper inline">
                          <input
                            type="text"
                            value={newTitle}
                            onChange={(e) => setNewTitle(e.target.value)}
                            placeholder="Enter new chat title"
                            className="rename-text-input"
                            autoFocus
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') {
                                handleRenameSubmit();
                              } else if (e.key === 'Escape') {
                                handleRenameCancel();
                              }
                            }}
                          />
                        </div>
                      ) : (
                        truncateTitle(session.Title)
                      )}
                    </div>

                    <div className="three-dots-menu-container">
                      {renameSessionId === session.SessionID ? null : (
                        <ADSButton>
                          <img
                            src={listItemIcon}
                            className={`chat-history-drawer-icon ${
                              openMenuSessionId === session.SessionID
                                ? 'highlighted'
                                : ''
                            }`}
                            alt="Item List Button"
                            onClick={(e) => handleThreeDotsClick(session.SessionID, e)}
                          />
                        </ADSButton>
                      )}
                      {openMenuSessionId === session.SessionID && !renameSessionId && (
                        <div className="session-dropdown-menu">
                          <div
                            className="session-dropdown-item"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleShareClick(session.SessionID);
                            }}
                          >
                            <span className="material-symbols-rounded dropdown-icon">
                              share_windows
                            </span>
                            Share
                          </div>
                          <div
                            className="session-dropdown-item"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleRenameClick(session.SessionID, session.Title);
                            }}
                          >
                            <span className="material-symbols-rounded dropdown-icon">
                              edit
                            </span>
                            Rename
                          </div>
                          <div
                            className="session-dropdown-item"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleSaveToLibraryClick(session.SessionID);
                            }}
                          >
                            <span className="material-symbols-rounded dropdown-icon bookmark-icon">
                              bookmark_add
                            </span>
                            Save to My Library
                          </div>
                          <div
                            className="session-dropdown-item delete"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleDeleteClick(session.SessionID);
                            }}
                          >
                            <span className="material-symbols-rounded dropdown-icon delete-icon">
                              delete_forever
                            </span>
                            Delete
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                <div className="chat-history-drawer-date-list-divider"></div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* ✅ Custom Delete Modal */}
      {showDeleteModal &&
        ReactDOM.createPortal(
          <div className="delete-modal-overlay">
            <div className="delete-modal">
              <h2>Delete Chat?</h2>
              <p>Are you sure you want to delete this chat? This action cannot be undone.</p>
              <div className="modal-buttons">
                <button onClick={handleCancelDelete}>Cancel</button>
                <button className="danger" onClick={handleConfirmDelete}>
                  Delete
                </button>
              </div>
            </div>
          </div>,
          document.body
        )}
    </>
  );
}

export default ChatHistoryDrawer;
