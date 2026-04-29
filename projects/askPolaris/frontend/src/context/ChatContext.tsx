import React, {
    createContext,
    useContext,
    useEffect,
    useState,
    useCallback,
} from 'react';

interface ChatSession {
    SessionID: string;
    Title: string;
    CreatedAt: string;
    UpdatedAt: string;
    // Add other properties as needed
}

interface ChatContextType {
    chatSessionId: string | null;
    setChatSessionId: (id: string | null) => void;
    chatSessionLoading: boolean;
    chatMessage: string;
    setChatMessage: (message: string) => void;
    currentStep: number;
    setCurrentStep: (step: number) => void;
    isPendingSession: boolean;
    setIsPendingSession: (pending: boolean) => void;
    activateSession: () => void;
    chatSessions: ChatSession[];
    setChatSessions: (sessions: ChatSession[]) => void;
    loadChatSessions: (userId: string) => Promise<void>;
    loadChatSessionsIfNeeded: (
        userId: string,
        currentSessionId: string
    ) => Promise<void>;
    chatSessionsLoading: boolean;
    isChatStarted: boolean;
    setIsChatStarted: (started: boolean) => void;
    refreshChat: () => void;
    refreshKey: number;
}

const ChatContext = createContext<ChatContextType | undefined>(undefined);

export const ChatProvider: React.FC<{ children: React.ReactNode }> = ({
    children,
}) => {
    const [chatSessionId, setChatSessionIdState] = useState<string | null>(
        null
    );
    const [chatMessage, setChatMessageState] = useState<string>('');
    const [currentStepState, setCurrentStepState] = useState<number>(0);
    const [chatSessionLoading, setChatSessionLoading] = useState(true);
    const [isPendingSession, setIsPendingSessionState] =
        useState<boolean>(false);
    const [chatSessions, setChatSessionsState] = useState<ChatSession[]>([]);
    const [chatSessionsLoading, setChatSessionsLoading] = useState(false);
    const [isChatStarted, setIsChatStartedState] = useState<boolean>(false);
    const [refreshKey, setRefreshKey] = useState(0);
    const [mostRecentSessionId, setMostRecentSessionId] = useState<
        string | null
    >(null);

    useEffect(() => {
        const storedId = localStorage.getItem('chatSessionId');
        const storedMessage = localStorage.getItem('chatMessage');
        const storedStep = localStorage.getItem('currentStep');
        const storedPending = localStorage.getItem('isPendingSession');
        const storedChatStarted = localStorage.getItem('isChatStarted');

        if (storedId) setChatSessionIdState(storedId);
        if (storedMessage) setChatMessageState(storedMessage);
        if (storedStep) setCurrentStepState(parseInt(storedStep));
        if (storedPending) setIsPendingSessionState(storedPending === 'true');
        if (storedChatStarted)
            setIsChatStartedState(storedChatStarted === 'true');

        setChatSessionLoading(false);
    }, []);

    const setChatSessionId = (id: string | null) => {
        setChatSessionIdState(id);
        if (id) {
            localStorage.setItem('chatSessionId', id);
        } else {
            localStorage.removeItem('chatSessionId');
        }
    };

    const setChatMessage = (message: string) => {
        setChatMessageState(message);
        localStorage.setItem('chatMessage', message);
    };

    const setCurrentStep = (step: number) => {
        setCurrentStepState(step);
        localStorage.setItem('currentStep', step.toString());
    };

    const setIsPendingSession = (pending: boolean) => {
        setIsPendingSessionState(pending);
        localStorage.setItem('isPendingSession', pending.toString());
    };

    const activateSession = () => {
        setIsPendingSessionState(false);
        localStorage.setItem('isPendingSession', 'false');
    };

    const setChatSessions = (sessions: ChatSession[]) => {
        setChatSessionsState(sessions);
    };

    const loadChatSessions = useCallback(async (userId: string) => {
        if (!userId) return;

        setChatSessionsLoading(true);
        try {
            const response = await fetch(
                `http://localhost:5001/api/chat/sessions/${userId}`,
                {
                    method: 'GET',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                }
            );
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();

            if (Array.isArray(data)) {
                setChatSessionsState(data);
                if (data.length > 0) {
                    setMostRecentSessionId(data[0].SessionID);
                }
            } else {
                setChatSessionsState([]);
                setMostRecentSessionId(null);
            }
        } catch (error) {
            console.error('❌ Error loading chat sessions:', error);
            setChatSessionsState([]);
            setMostRecentSessionId(null);
        } finally {
            setChatSessionsLoading(false);
        }
    }, []);

    const loadChatSessionsIfNeeded = useCallback(
        async (userId: string, currentSessionId: string) => {
            if (!userId) return;

            if (mostRecentSessionId !== currentSessionId) {
                await loadChatSessions(userId);
            }
        },
        [mostRecentSessionId, loadChatSessions]
    );

    const setIsChatStarted = (started: boolean) => {
        setIsChatStartedState(started);
        localStorage.setItem('isChatStarted', started.toString());
    };

    const refreshChat = () => {
        setRefreshKey((prevKey) => prevKey + 1);
    };

    if (chatSessionLoading) return null;

    return (
        <ChatContext.Provider
            value={{
                chatSessionId,
                setChatSessionId,
                chatSessionLoading,
                chatMessage,
                setChatMessage,
                currentStep: currentStepState,
                setCurrentStep,
                isPendingSession,
                setIsPendingSession,
                activateSession,
                chatSessions,
                setChatSessions,
                loadChatSessions,
                loadChatSessionsIfNeeded,
                chatSessionsLoading,
                isChatStarted,
                setIsChatStarted,
                refreshChat,
                refreshKey,
            }}
        >
            {children}
        </ChatContext.Provider>
    );
};

export const useChat = () => {
    const context = useContext(ChatContext);
    if (!context) throw new Error('useChat must be used within ChatProvider');
    return context;
};
