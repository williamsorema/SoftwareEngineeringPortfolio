import './Navrail.css';
import { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import PagesURL from '../../../../router/routes';
import { ADSButton } from '@sscatlas/atlas-design-system-react';
import { useAuth } from '../../../../context/AuthContext';
import { useChat } from '../../../../context/ChatContext';

import ChatHistoryDrawer from '../ChatHistoryDrawer/ChatHistoryDrawer';
import MyLibraryDrawer from '../MyLibraryDrawer/MyLibraryDrawer';

import askPolarisLogo from '../../../../assets/images/navrail/askpolaris-logo.svg';
import dicoveryLearnIcon from '../../../../assets/images/navrail/discovery-&-learn.svg';

function Navrail() {
    const [isOpenChatHistory, setIsOpenChatHistory] = useState<boolean>(false);
    const [isOpenMyLibrary, setIsOpenMyLibrary] = useState<boolean>(false);
    const [isDarkMode, setIsDarkMode] = useState<boolean>(false);
    const { user } = useAuth();
    const navigate = useNavigate();
    const {
        setChatSessionId,
        setCurrentStep,
        setIsPendingSession,
        chatSessions,
        chatSessionsLoading,
        refreshChat,
        loadChatSessions,
    } = useChat();

    // Open and Close Drawer Function
    function toggleChatHistoryDrawer() {
        setIsOpenMyLibrary(false);
        setIsOpenChatHistory((prev) => !prev);
    }

    // Open and Close Drawer Function
    function toggleMyLibrary() {
        setIsOpenChatHistory(false);
        setIsOpenMyLibrary((prev) => !prev);
    }

    // Light/Dark Mode Switch Function
    function toggleTheme() {
        setIsDarkMode((prev) => !prev);
    }

    // Load chat sessions on component mount
    useEffect(() => {
        if (user?.UserID) {
            loadChatSessions(user.UserID);
        }
    }, [user?.UserID, loadChatSessions]);

    // Light/Dark Change on isDarkMode Change
    useEffect(() => {
        if (isDarkMode) {
            document.documentElement.classList.add('dark');
        } else {
            document.documentElement.classList.remove('dark');
        }
    }, [isDarkMode]);

    const startNewChat = () => {
        // Clear current session state - Chat component will create new pending session
        setChatSessionId(null);
        setCurrentStep(0);
        setIsPendingSession(false);

        // Clear conversation-related localStorage
        localStorage.removeItem('chatMessage');
        localStorage.removeItem('isChatStarted');
        localStorage.removeItem('isPendingSession');

        console.log('Starting new chat - cleared session state');
        navigate(PagesURL.chat);
    };

    return (
        <>
            {/* Navrail */}
            <div id="navrail">
                {/* Main Navrail Links */}
                <div className="navrail-navlinks">
                    {/* Logo/Home */}
                    <Link to={PagesURL.chat} onClick={refreshChat}>
                        <div className="navrail-button-container--logo">
                            <img src={askPolarisLogo} alt="Polaris Home Logo" />
                        </div>
                    </Link>

                    {/* Start New Chat */}
                    <div
                        className="navrail-button-container--newchat"
                        onClick={startNewChat}
                    >
                        <ADSButton>
                            <span className="material-symbols-outlined">
                                chat_add_on
                            </span>
                        </ADSButton>
                    </div>

                    {/* Home */}
                    <Link to={PagesURL.chat} onClick={refreshChat}>
                        <div className="navrail-button-container--navigation">
                            <ADSButton>
                                <span className="material-symbols-outlined navrail-material-symbol">
                                    home_app_logo
                                </span>
                            </ADSButton>
                        </div>
                    </Link>

                    {/* Discovery & Learn */}
                    <div className="navrail-button-container--navigation">
                        <ADSButton>
                            <img src={dicoveryLearnIcon} alt="Settings Icon" />
                        </ADSButton>
                    </div>

                    {/* My Library */}
                    <div 
                        className="navrail-button-container--navigation"
                        onClick={toggleMyLibrary}
                    >
                        <ADSButton>
                            <span className="material-symbols-outlined navrail-material-symbol">
                                grid_view
                            </span>
                        </ADSButton>
                    </div>

                    {/* My Chat History */}
                    <div
                        className="navrail-button-container--navigation"
                        onClick={toggleChatHistoryDrawer}
                    >
                        <ADSButton>
                            <span className="material-symbols-outlined navrail-material-symbol">
                                list_alt
                            </span>
                        </ADSButton>
                    </div>
                </div>

                {/* Utility */}
                <div className="navrail-utility">
                    <div className="navrail-divider"></div>

                    {/* Switch to Light/Dark Mode */}
                    <div
                        className="navrail-button-container--navigation"
                        onClick={toggleTheme}
                    >
                        <ADSButton>
                            <span className="material-symbols-outlined navrail-material-symbol">
                                light_mode
                            </span>
                        </ADSButton>
                    </div>

                    {/* Settings */}
                    <Link to={PagesURL.profile}>
                        <div className="navrail-button-container--navigation">
                            <ADSButton>
                                <span className="material-symbols-outlined navrail-material-symbol">
                                    settings
                                </span>
                            </ADSButton>
                        </div>
                    </Link>
                </div>
            </div>

            {/* Chat History Drawer Open */}
            {isOpenChatHistory && (
                <div
                    className={`drawer-container ${isOpenChatHistory ? 'slide-in' : 'slide-out'}`}
                >
                    <ChatHistoryDrawer
                        toggleDrawer={toggleChatHistoryDrawer}
                        chatSessions={chatSessions}
                        chatSessionsLoading={chatSessionsLoading}
                    />
                </div>
            )}

            {/* My Library Drawer Open */}
            {isOpenMyLibrary && (
                <div
                    className={`drawer-container ${isOpenMyLibrary ? 'slide-in' : 'slide-out'}`}
                >
                    <MyLibraryDrawer
                        toggleDrawer={toggleMyLibrary}
                        chatSessions={chatSessions}
                        chatSessionsLoading={chatSessionsLoading}
                    />
                </div>
            )}
        </>
    );
}

export default Navrail;
