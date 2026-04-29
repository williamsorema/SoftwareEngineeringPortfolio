import './Chat.css';
import React, { useLayoutEffect } from 'react';
import { ADSButton, ADSIconButton } from '@sscatlas/atlas-design-system-react';
import { useState, useEffect, useRef, useCallback } from 'react';
import { flushSync } from 'react-dom';
import { useAuth } from '../../../../context/AuthContext';
import { useChat } from '../../../../context/ChatContext';
import {
    getChatSession,
    getChatSessionPaginated,
    createPendingSession,
    postChatPrompt,
    postChatMessageStreaming,
    getWizardSelections,
    clearWizardSelectionsCache,
    postSelectedOption
} from '../../../../api';

/* Components */
import Navbar from '../Navbar/Navbar';
import BubbleChatEntryUser from './bubbles/options-bubbles/BubbleITOption/BubbleITOption';
import BubbleIssues from './bubbles/options-bubbles/BubbleIssues/BubbleIssues';
import BubbleDevices from './bubbles/options-bubbles/BubbleDevices/BubbleDevices';
import ChatAskPolarisBubble from './bubbles/askpolaris-bubbles/ChatAskpolarisBubble/ChatAskpolarisBubble';
import ChatUserBubble from './bubbles/user-bubbles/ChatUserBubble/ChatUserBubble';
import ChatUserAvatar from './bubbles/helper-bubbles/ChatUserAvatar/ChatUserAvatar';
import ChatAskPolarisAvatar from './bubbles/helper-bubbles/ChatAskpolarisAvatar/ChatAskPolarisAvatar';
import ChatUserBubbleOption from './bubbles/helper-bubbles/ChatUserBubbleOption/ChatUserBubbleOption';
import ChatAskpolarisBubbleOption from './bubbles/helper-bubbles/ChatAskpolarisBubbleOption/ChatAskpolarisBubbleOption';

/* Images */
import askPolaris from '../../../../assets/images/chat/polaris_mascot.svg';

// Feature flag for lazy loading - set to true to enable pagination
// IMPORTANT: Backend must support the /paginated endpoint before enabling
// Benefits: Faster initial loads, better memory usage, improved scroll performance
// Drawbacks: More complex state management, additional API calls
// Recommended: Enable for chats with >50 messages or when performance issues arise
const ENABLE_LAZY_LOADING = true; // TEMPORARILY DISABLED FOR DEBUGGING - Set back to true after testing
const MESSAGES_PER_PAGE = 20;

function Chat() {
    const [inputValue, setInputValue] = useState('');
    const [chatSession, setChatSession] = useState<any[]>([]); // Variable To Store Fetched Chat Session Array
    const [conversation, setConversation] = useState<
        { sender: 'user' | 'ai'; message: string; attachedFile?: any }[]
    >([]); // Use state for storing conversation
    const bottomRef = useRef<HTMLDivElement>(null); // Keeps track of scrollability
    const scrollContainerRef = useRef<HTMLDivElement>(null); // Ref for the scrollable container

    // State to manage scroll position preservation when loading older messages
    const [scrollInfo, setScrollInfo] = useState({ top: 0, height: 0 });
    const wasLoadingMore = useRef(false);

    // State to control visibility of the initial greetings and wizard
    const [showChatBeginning, setShowChatBeginning] = useState(false);

    // State to track when a new pending session is being created
    const [isCreatingSession, setIsCreatingSession] = useState(false);

    // New state to track which steps were visible when chat started
    const [visibleStepsOnChatStart, setVisibleStepsOnChatStart] = useState<
        number[]
    >([]);

    // Track the previous session ID to detect session changes
    const [previousSessionId, setPreviousSessionId] = useState<string | null>(
        null
    );

    // Add loading state for session data
    const [isSessionLoading, setIsSessionLoading] = useState(false);

    // Add wizard selections state to prevent components from loading them individually
    const [, setWizardSelections] = useState<any>({});

    const currentHour = new Date().getHours(); // Get current hour
    const [streamingIndex, setStreamingIndex] = useState<number | null>(null); // Index of the currently streaming AI message
    const [isSendingMessage, setIsSendingMessage] = useState(false); // Track if we're currently sending a message

    // Pagination state for lazy loading
    const [currentPage, setCurrentPage] = useState(0);
    const [hasMoreMessages, setHasMoreMessages] = useState(true);
    const [isLoadingMore, setIsLoadingMore] = useState(false);
    const [totalMessageCount, setTotalMessageCount] = useState(0);

    // Recomendation Level State
    const [showRecomendationModal, setShowRecomendationModal] = useState(false);

    const toggleRecomendationModal = () => {
        setShowRecomendationModal((prev) => !prev);
        setShowUploadModal(false); // Close upload modal if open
    }

    // File upload state
    const [showUploadModal, setShowUploadModal] = useState(false);
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [uploading, setUploading] = useState(false);
    const [uploaded, setUploaded] = useState(false);
    const fileInputRef = useRef<HTMLInputElement>(null);

    const openUploadModal = () => {
        setShowUploadModal(true);
        setUploading(false);
        setUploaded(false);
        setShowRecomendationModal(false); // Close recommendations modal if open
    };

    const cancelUploadModal = () => {
        setShowUploadModal(false);
        setSelectedFile(null);
        setUploading(false);
        setUploaded(false);
    };

    const handleFileUpload = () => {
        if (!selectedFile) return;

        setUploading(true);
        setTimeout(() => {
            setUploading(false);
            setUploaded(true);
        }, 2000);

        setTimeout(() => {
            setShowUploadModal(false);
        }, 3000); // Close upload modal after 1 seconds
    };

    const { user } = useAuth();
    const {
        chatMessage,
        setChatMessage,
        chatSessionId,
        setChatSessionId,
        currentStep,
        setCurrentStep,
        isPendingSession,
        setIsPendingSession,
        activateSession,
        loadChatSessions,
        loadChatSessionsIfNeeded,
        isChatStarted,
        setIsChatStarted,
        refreshKey,
    } = useChat();

    const conversationRef = useRef(conversation);

    // Refs to track current pagination state for scroll handler (to avoid stale closures)
    const isLoadingMoreRef = useRef(isLoadingMore);
    const hasMoreMessagesRef = useRef(hasMoreMessages);
    const currentPageRef = useRef(currentPage);
    const isSessionLoadingRef = useRef(isSessionLoading);

    // Reset state when switching to a new chat session
    useEffect(() => {
        if (chatSessionId !== previousSessionId) {
            console.log(
                'Session changed from',
                previousSessionId,
                'to',
                chatSessionId
            );

            // Immediately clear out old message data to prevent flicker
            setChatSession([]);
            setConversation([]);

            // Reset all relevant state
            setVisibleStepsOnChatStart([]);
            setIsChatStarted(false);
            setWizardSelections({}); // Reset wizard selections
            setShowChatBeginning(false); // Hide beginning for new session until we know its state

            // Reset pagination state
            setCurrentPage(0);
            setHasMoreMessages(true);
            setIsLoadingMore(false);
            setTotalMessageCount(0);

            // Clear wizard selections cache for the previous session
            if (previousSessionId) {
                clearWizardSelectionsCache(previousSessionId);
            }

            // Clear localStorage for chat started state
            localStorage.removeItem('isChatStarted');

            // Only reset currentStep for new sessions (pending sessions)
            if (isPendingSession) {
                setCurrentStep(0);
            }

            setPreviousSessionId(chatSessionId);
        }
    }, [
        chatSessionId,
        previousSessionId,
        isPendingSession,
        setCurrentStep,
        setIsChatStarted,
    ]);

    // Determine visible steps for existing sessions based on wizard selections
    const determineVisibleStepsFromSelections = async (sessionId: string) => {
        try {
            const selections = await getWizardSelections(sessionId);
            console.log('Wizard selections for session:', selections);

            const visibleSteps = [0]; // Always show the first step
            let appropriateCurrentStep = 0;

            // Step 1: Show BubbleIssues if HelpNeeded was selected
            if (selections.HelpNeeded) {
                visibleSteps.push(1);
                appropriateCurrentStep = 1;

                // If IssueType is selected but IssueContext is not, stay at step 1
                // (this shows the issue bubbles with subcategory dropdown)
                if (selections.IssueType && !selections.IssueContext) {
                    appropriateCurrentStep = 1; // Stay at issues step
                }
            }

            // Step 2: Show BubbleDevices only if BOTH IssueType AND IssueContext are selected
            // AND IssueContext is not empty/null/undefined
            if (
                selections.IssueType &&
                selections.IssueContext &&
                selections.IssueContext !== '' &&
                selections.IssueContext !== null &&
                selections.IssueContext !== undefined
            ) {
                visibleSteps.push(2);
                appropriateCurrentStep = 2;
            }

            // Step 3: Show final prompt if device or software was selected
            if (selections.device || selections.Software) {
                visibleSteps.push(3);
                appropriateCurrentStep = 3;
            }

            console.log('Step determination:', {
                HelpNeeded: selections.HelpNeeded,
                IssueType: selections.IssueType,
                IssueContext: selections.IssueContext,
                IssueContextValid:
                    selections.IssueContext &&
                    selections.IssueContext !== '' &&
                    selections.IssueContext !== null,
                device: selections.device,
                Software: selections.Software,
                visibleSteps,
                appropriateCurrentStep,
            });

            return { visibleSteps, appropriateCurrentStep, selections };
        } catch (error) {
            console.error('Error determining visible steps:', error);
            // Default to just the first step if we can't determine
            return {
                visibleSteps: [0],
                appropriateCurrentStep: 0,
                selections: {},
            };
        }
    };

    // Combined session loading effect
    useEffect(() => {
        const loadSessionData = async () => {
            // Only load data if we have a sessionId and it's different from the previous one
            if (!chatSessionId || chatSessionId === previousSessionId) {
                return;
            }

            setIsSessionLoading(true);

            try {
                // For pending sessions, it's a new chat, so show the beginning
                if (isPendingSession) {
                    setIsSessionLoading(false);
                    setShowChatBeginning(true);
                    return;
                }

                // Choose loading method based on feature flag
                let chatHistoryPromise: Promise<any[]>;

                if (ENABLE_LAZY_LOADING) {
                    // Use paginated loading
                    chatHistoryPromise = new Promise<any[]>(async (resolve) => {
                        const result = await getChatSessionPaginated(
                            chatSessionId,
                            0,
                            MESSAGES_PER_PAGE
                        );
                        if (result) {
                            setHasMoreMessages(result.hasMore);
                            setTotalMessageCount(result.totalCount);
                            setCurrentPage(0);
                            // If there are no more messages to load, show the beginning
                            if (!result.hasMore) {
                                setShowChatBeginning(true);
                            }
                            resolve(result.messages);
                        } else {
                            resolve([]);
                        }
                    });
                } else {
                    // Use regular loading (current behavior)
                    chatHistoryPromise = new Promise<any[]>((resolve) => {
                        const tempSetChatSession: React.Dispatch<
                            React.SetStateAction<any[]>
                        > = (value) => {
                            const data =
                                typeof value === 'function' ? value([]) : value;
                            resolve(data);
                        };
                        // With regular loading, all messages are loaded, so show the beginning
                        setShowChatBeginning(true);
                        getChatSession(chatSessionId, tempSetChatSession);
                    });
                }

                const [chatHistory, wizardData] = await Promise.all([
                    chatHistoryPromise,
                    determineVisibleStepsFromSelections(chatSessionId),
                ]);

                // Now set all states at once
                flushSync(() => {
                    setChatSession(chatHistory);
                    setWizardSelections(wizardData.selections || {}); // Store wizard selections

                    if (chatHistory.length > 0) {
                        // This session has actual chat messages
                        setIsChatStarted(true);
                        setVisibleStepsOnChatStart(wizardData.visibleSteps);
                        setCurrentStep(wizardData.appropriateCurrentStep);
                    } else {
                        // Empty session - just set the wizard step
                        setIsChatStarted(false);
                        setCurrentStep(wizardData.appropriateCurrentStep);
                    }
                });

                // Scroll to bottom after everything is rendered
                setTimeout(() => {
                    bottomRef.current?.scrollIntoView({ behavior: 'auto' });
                }, 0);
            } catch (error) {
                console.error('Error loading session data:', error);
            } finally {
                setIsSessionLoading(false);
            }
        };

        loadSessionData();
    }, [chatSessionId, isPendingSession, refreshKey]);

    // Function to load more messages (for lazy loading)
    const loadMoreMessages = useCallback(async () => {
        // Use refs to get current values to avoid stale closures
        const currentIsLoadingMore = isLoadingMoreRef.current;
        const currentHasMoreMessages = hasMoreMessagesRef.current;
        const currentPageValue = currentPageRef.current;

        if (
            !ENABLE_LAZY_LOADING ||
            !chatSessionId ||
            currentIsLoadingMore ||
            !currentHasMoreMessages
        ) {
            return;
        }

        const scrollContainer = scrollContainerRef.current;
        if (!scrollContainer) return;

        // Capture scroll info before loading starts
        setScrollInfo({
            top: scrollContainer.scrollTop,
            height: scrollContainer.scrollHeight,
        });

        setIsLoadingMore(true);

        try {
            const nextPage = currentPageValue + 1;
            const result = await getChatSessionPaginated(
                chatSessionId,
                nextPage,
                MESSAGES_PER_PAGE
            );

            if (result && result.messages.length > 0) {
                // Prepend older messages to the beginning (they come in chronological order)
                setChatSession((prev) => [
                    ...result.messages, // Older messages go first
                    ...prev, // Existing messages stay after
                ]);
                setHasMoreMessages(result.hasMore);
                setCurrentPage(nextPage);
                // If we've loaded the last page, show the beginning
                if (!result.hasMore) {
                    setShowChatBeginning(true);
                }
            } else {
                setHasMoreMessages(false);
                setShowChatBeginning(true); // No more messages, show beginning
            }
        } catch (error) {
            console.error('Error loading more messages:', error);
            setHasMoreMessages(false);
        } finally {
            setIsLoadingMore(false);
        }
    }, [chatSessionId]);

    // Scroll detection for lazy loading
    useEffect(() => {
        if (!ENABLE_LAZY_LOADING) return;

        let scrollTimeout: NodeJS.Timeout | null = null;

        const handleScroll = (event: Event) => {
            const target = event.target as HTMLElement;

            if (!target) return;

            // Debounce scroll events to prevent excessive calls
            if (scrollTimeout) {
                clearTimeout(scrollTimeout);
            }

            scrollTimeout = setTimeout(() => {
                // Use refs to get current values and avoid stale closures
                const isCurrentlySessionLoading = isSessionLoadingRef.current;
                const isCurrentlyLoadingMore = isLoadingMoreRef.current;
                const hasCurrentlyMoreMessages = hasMoreMessagesRef.current;

                // **THE FIX**: Don't do anything if the initial session is loading OR if we're already loading more.
                if (
                    isCurrentlySessionLoading ||
                    isCurrentlyLoadingMore ||
                    !hasCurrentlyMoreMessages
                ) {
                    return;
                }

                // Check if user scrolled near the top (within 200px for better detection)
                if (target.scrollTop <= 200) {
                    loadMoreMessages();
                }
            }, 100); // 100ms debounce
        };

        // Use the ref instead of querySelector to ensure we get the current element
        const scrollContainer = scrollContainerRef.current;

        if (scrollContainer) {
            scrollContainer.addEventListener('scroll', handleScroll);

            return () => {
                if (scrollTimeout) {
                    clearTimeout(scrollTimeout);
                }
                scrollContainer.removeEventListener('scroll', handleScroll);
            };
        }
    }, [chatSessionId, loadMoreMessages]);

    // Handle send chat message to AI
    const handleSend = async () => {
        // Don't allow sending if input is empty (unless file is selected), if AI is currently responding, or if we're already sending a message
        if ((inputValue.trim() === '' && !selectedFile) || streamingIndex !== null || isSendingMessage) return;

        const userMsg =
            inputValue.trim() ||
            (selectedFile ? `[Uploaded file: ${selectedFile.name}]` : '');

        // Capture which steps are currently visible before starting chat
        if (!isChatStarted) {
            const currentlyVisibleSteps: number[] = [];
            if (currentStep >= 0) currentlyVisibleSteps.push(0); // BubbleChatEntryUser
            if (currentStep >= 1) currentlyVisibleSteps.push(1); // BubbleIssues
            if (currentStep >= 2) currentlyVisibleSteps.push(2); // BubbleDevices
            if (currentStep >= 3) currentlyVisibleSteps.push(3); // ChatAskPolarisBubble

            // Force synchronous state updates to prevent race conditions
            flushSync(() => {
                setVisibleStepsOnChatStart(currentlyVisibleSteps);
                setIsChatStarted(true);
            });
        }

        // Activate session on first user input
        if (isPendingSession) {
            activateSession();
        }

        // Don't automatically advance currentStep when chat starts
        // Keep the current step as is to preserve visible bubble state

        // Add user message with attached file info if present
        const userMessage: any = { sender: 'user', message: userMsg };
        if (selectedFile) {
            userMessage.attachedFile = {
                fileName: selectedFile.name,
                fileSize: selectedFile.size,
                contentType: selectedFile.type,
            };
        }

        setConversation((prev) => [...prev, userMessage]);
        setInputValue(''); // Clear input

        // Clear selected file immediately when message is sent (like ChatGPT)
        const currentFile = selectedFile;
        setSelectedFile(null);
        if (fileInputRef.current) {
            fileInputRef.current.value = '';
        }

        // Set sending state to true to prevent multiple sends
        setIsSendingMessage(true);

        try {
            // Add a placeholder AI message that we'll update in real-time
            const aiMessageIndex = conversation.length + 1; // The index where AI message will be
            setConversation((prev) => [...prev, { sender: 'ai', message: '' }]);

            // Function to update the streaming AI response
            const updateStreamingMessage = (content: string) => {
                setConversation((prev) => {
                    const newConversation = [...prev];
                    const aiMessageIdx = newConversation.length - 1;
                    setStreamingIndex(aiMessageIndex); // Set active streaming index to keep track of current chat to glow
                    if (
                        newConversation[aiMessageIdx] &&
                        newConversation[aiMessageIdx].sender === 'ai'
                    ) {
                        newConversation[aiMessageIdx] = {
                            ...newConversation[aiMessageIdx],
                            message: content,
                        };
                    }
                    return newConversation;
                });
            };

            let result: any = null;

            if (currentFile) {
                // Use file upload endpoint with streaming for file uploads
                result = await postChatPrompt(
                    chatSessionId,
                    userMsg,
                    user?.UserID,
                    updateStreamingMessage, // Use our streaming update function
                    'auto', // include_files
                    currentFile // use captured file reference
                );
            } else {
                // Use streaming chat message endpoint for text-only messages
                result = await postChatMessageStreaming(
                    chatSessionId,
                    userMsg,
                    user?.UserID,
                    updateStreamingMessage // Use our streaming update function
                );
            }

            // Streaming chat glowing is complete:
            console.log('AI Response streaming completed');
            setTimeout(() => {
                setStreamingIndex(null); // Clear after streaming ends
                bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
            }, 500); // Delay to soften exit

            // Streaming is complete
            console.log('AI Response streaming completed');

            // Refresh chat sessions to update the order only if needed
            // Add delay to let backend finish processing the message
            if (user?.UserID && chatSessionId) {
                setTimeout(async () => {
                    try {
                        await loadChatSessionsIfNeeded(
                            user.UserID,
                            chatSessionId
                        );
                    } catch (error) {
                        console.error('Error refreshing chat sessions:', error);
                    }
                }, 2000); // 2 second delay
            }
        } catch (error) {
            console.error('Error sending message:', error);
            // Update the last AI message with error message
            setConversation((prev) => {
                const newConversation = [...prev];
                const aiMessageIdx = newConversation.length - 1;
                if (
                    newConversation[aiMessageIdx] &&
                    newConversation[aiMessageIdx].sender === 'ai'
                ) {
                    newConversation[aiMessageIdx] = {
                        ...newConversation[aiMessageIdx],
                        message:
                            'Sorry, something went wrong. Please try again.',
                    };
                } else {
                    // If no AI message placeholder exists, add error message
                    newConversation.push({
                        sender: 'ai',
                        message:
                            'Sorry, something went wrong. Please try again.',
                    });
                }
                return newConversation;
            });
        } finally {
            // Always reset sending state when done
            setIsSendingMessage(false);
        }
    };

    // Helper function to determine if a step should be shown
    const shouldShowStep = (stepNumber: number) => {
        if (!isChatStarted) {
            // Before chat starts, show steps based on currentStep (normal flow)
            return currentStep >= stepNumber;
        } else {
            // After chat starts, only show steps that were visible when chat started
            return visibleStepsOnChatStart.includes(stepNumber);
        }
    };

    // Load chat sessions when user is available
    useEffect(() => {
        if (user?.UserID) {
            loadChatSessions(user.UserID);
        }
    }, [user?.UserID, loadChatSessions]);

    // Check if we need to create a pending session
    useEffect(() => {
        const createSession = async () => {
            // Don't create if we already have a session ID
            if (chatSessionId) return;

            // Don't create if user is not loaded yet
            if (!user?.UserID) return;

            setIsCreatingSession(true);
            try {
                await createPendingSession(
                    user,
                    setChatSessionId,
                    setIsPendingSession
                );
            } catch (error) {
                console.error('Failed to create pending session:', error);
            } finally {
                setIsCreatingSession(false);
            }
        };

        createSession();
    }, [user?.UserID, chatSessionId, setChatSessionId, setIsPendingSession]);

    // This effect scrolls to the bottom when new messages are added
    useEffect(() => {
        // Get the previous conversation state from the ref
        const prevConversation = conversationRef.current;

        // Check if a new message was added
        const hasNewMessage = conversation.length > prevConversation.length;

        // Scroll if new message added
        if (hasNewMessage) {
            bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
        }
    }, [conversation]);

    // This effect scrolls to the bottom ONLY when the wizard step changes.
    useEffect(() => {
        if (currentStep > 0 && !isSessionLoading) {
            bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
        }
    }, [currentStep, isSessionLoading]);

    // This effect preserves scroll position when loading more messages by firing
    // precisely when the loading state transitions from true to false.
    useLayoutEffect(() => {
        if (
            wasLoadingMore.current &&
            !isLoadingMore &&
            scrollContainerRef.current
        ) {
            const scrollContainer = scrollContainerRef.current;
            const heightDifference =
                scrollContainer.scrollHeight - scrollInfo.height;
            scrollContainer.scrollTop = scrollInfo.top + heightDifference;
        }

        // Keep track of the previous loading state for the next render.
        wasLoadingMore.current = isLoadingMore;
    }, [isLoadingMore, scrollInfo]);

    // Handle file selection
    const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
        const file = event.target.files?.[0];
        if (file) {
            setSelectedFile(file);
        }
    };

    // Handle file removal
    const removeSelectedFile = () => {
        setSelectedFile(null);
        if (fileInputRef.current) {
            fileInputRef.current.value = '';
        }
    };

    // Handle selection of wizard options
    const handleSelectionSkill = async (label: string) => {
        setShowRecomendationModal(false); // Close recommendations modal if open
        
        if (isChatStarted) return; // Prevent changes if actual chatting has started (no visual change)

        // Activate session on first wizard interaction
        if (isPendingSession) {
            activateSession();
        }

        // Always update the backend with the new selection
        const success = await postSelectedOption(
            chatSessionId,
            user?.UserID,
            'Current Persona Skill Level',
            label
        );

        // Refresh chat sessions to update the order only if needed
        if (success && user?.UserID && chatSessionId) {
            await loadChatSessionsIfNeeded(user.UserID, chatSessionId);
        }
    };

    useEffect(() => {
        // Update the ref *after* the render to hold the previous state in the next render
        conversationRef.current = conversation;
    });

    // Keep pagination refs updated to avoid stale closures in scroll handler
    useEffect(() => {
        isLoadingMoreRef.current = isLoadingMore;
    }, [isLoadingMore]);

    useEffect(() => {
        hasMoreMessagesRef.current = hasMoreMessages;
    }, [hasMoreMessages]);

    useEffect(() => {
        currentPageRef.current = currentPage;
    }, [currentPage]);

    useEffect(() => {
        isSessionLoadingRef.current = isSessionLoading;
    }, [isSessionLoading]);

    return (
        <>
            {/* Chat Container */}
            <div className="chat">
                {/* Navbar */}
                <Navbar />

                {/*Chat Main */}
                <div className="chat-main">
                    {/* Chat Conversation */}
                    <div className="chat-conversation" ref={scrollContainerRef}>
                        {/* Show loading spinner while session is loading OR creating */}
                        {isSessionLoading || isCreatingSession ? (
                            <div className="chat-loading-overlay">
                                <div className="headline-medium">
                                    {isCreatingSession
                                        ? 'Starting new chat...'
                                        : 'Loading chat session...'}
                                </div>
                                <div className="chat-loading-spinner"></div>
                            </div>
                        ) : (
                            <>
                                {/* Loading indicator for lazy loading more messages */}
                                {ENABLE_LAZY_LOADING && isLoadingMore && (
                                    <div className="chat-loading-more">
                                        <div className="chat-loading-spinner"></div>
                                        <span className="body-small">
                                            Loading older messages...
                                        </span>
                                    </div>
                                )}

                                {/* Load more button (optional alternative to scroll detection) */}
                                {ENABLE_LAZY_LOADING &&
                                    !isLoadingMore &&
                                    hasMoreMessages &&
                                    chatSession.length > 0 && (
                                        <div
                                            className="chat-load-more-container"
                                            onClick={loadMoreMessages}
                                        >
                                            <ADSButton>
                                                <span className="body-medium">
                                                    Load older messages (
                                                    {totalMessageCount -
                                                        chatSession.length}{' '}
                                                    remaining)
                                                </span>
                                            </ADSButton>
                                        </div>
                                    )}

                                {/* Conditionally render the entire "beginning of chat" block */}
                                {showChatBeginning && (
                                    <>
                                        {/* Bubble Chat Grettings*/}
                                        {currentHour < 12 && (
                                            <div className="chat-conversation-greetings">
                                                <span className="material-symbols-outlined material-greetings-morning">
                                                    light_mode
                                                </span>
                                                <p className="title-large">
                                                    Good Morning,{' '}
                                                    {user?.Rank_Grade}{' '}
                                                    {user?.Name}
                                                </p>
                                            </div>
                                        )}

                                        {currentHour >= 12 &&
                                            currentHour < 18 && (
                                                <div className="chat-conversation-greetings">
                                                    <span className="material-symbols-outlined material-greetings-afternoon">
                                                        partly_cloudy_day
                                                    </span>
                                                    <p className="title-large">
                                                        Good Afternoon,{' '}
                                                        {user?.Rank_Grade}{' '}
                                                        {user?.Name}
                                                    </p>
                                                </div>
                                            )}

                                        {currentHour >= 18 && (
                                            <div className="chat-conversation-greetings">
                                                <span className="material-symbols-outlined material-greetings-night">
                                                    bedtime
                                                </span>
                                                <p className="title-large">
                                                    Good Night,{' '}
                                                    {user?.Rank_Grade}{' '}
                                                    {user?.Name}
                                                </p>
                                            </div>
                                        )}

                                        {/* Bubble AI Greetings */}
                                        <div className="chat-converation-ai">
                                            <div className="chat-conversation-bubble-polaris headline-medium">
                                                <img
                                                    src={askPolaris}
                                                    className="bubble-icon-mascot"
                                                />
                                                <p className="">
                                                    I'm Polaris, your friendly
                                                    neighborhood IT expert. I'm
                                                    here to help you with your
                                                    IT needs.
                                                </p>
                                            </div>

                                            <div className="chat-conversation-bubble-polaris bubble-1 title-medium">
                                                <p className="bubble-1-text">
                                                    I can help you with your IT
                                                    issues, answer any IT
                                                    questions or inquiries, or
                                                    if you want to learn more
                                                    about any IT topics. Let's
                                                    get started shall we?
                                                </p>
                                            </div>

                                            <div className="chat-conversation-bubble-polaris bubble-1 title-medium">
                                                <p className="bubble-1-text">
                                                    So, what can I help with{' '}
                                                    {user?.Name?.split(' ')[0]}?
                                                </p>
                                            </div>
                                        </div>

                                        {/* Bubble Chat Entry For It Help Selection */}
                                        {shouldShowStep(0) && (
                                            <div className="chat-converation-user-wrapper">
                                                <div className="chat-converation-user">
                                                    <BubbleChatEntryUser />
                                                </div>
                                            </div>
                                        )}

                                        {/* Bubble Issue Type Selection */}
                                        {shouldShowStep(1) && (
                                            <div className="chat-converation-ai">
                                                <ChatAskPolarisAvatar />
                                                <BubbleIssues />
                                            </div>
                                        )}

                                        {/* Bubble Device Selection */}
                                        {shouldShowStep(2) && (
                                            <div className="chat-converation-ai">
                                                <BubbleDevices />
                                            </div>
                                        )}

                                        {/* User Chat Prompt */}
                                        {shouldShowStep(3) && (
                                            <ChatAskPolarisBubble
                                                title={`Thanks ${user?.Name?.split(' ')[0]}. Lastly, so I can accurately diagnose the issue and provide you the right solution, can you please provide additional details about the issue in the chat below?`}
                                                body="You may detail the steps you took or any error messages you received or any actions you took to remedy the issue."
                                            />
                                        )}
                                    </>
                                )}

                                {/* Chat Session Map */}
                                {chatSession.map((sessions) => (
                                    <React.Fragment
                                        key={
                                            sessions.ChatID ||
                                            sessions.UserMessage
                                        }
                                    >
                                        <div className="chat-converation-user-wrapper">
                                            <div className="chat-converation-user">
                                                <ChatUserAvatar />
                                                <ChatUserBubble
                                                    body={sessions.UserMessage}
                                                    attachedFile={
                                                        sessions.AttachedFile
                                                    }
                                                />
                                                <ChatUserBubbleOption
                                                    body={sessions.UserMessage}
                                                />
                                            </div>
                                        </div>

                                        <div className="chat-converation-ai">
                                            <ChatAskPolarisAvatar />
                                            <ChatAskPolarisBubble
                                                title=""
                                                body={sessions.BotResponse}
                                                isStreaming={false}
                                            />
                                            <ChatAskpolarisBubbleOption 
                                                body={sessions.BotResponse}
                                            />
                                        </div>
                                    </React.Fragment>
                                ))}

                                {/* User Chat Prompt */}
                                {conversation.map((entry, index) =>
                                    entry.sender === 'user' ? (
                                        <div
                                            className="chat-converation-user-wrapper"
                                            key={`user-${index}`}
                                        >
                                            <div className="chat-converation-user">
                                                <ChatUserAvatar />
                                                <ChatUserBubble
                                                    body={entry.message}
                                                    attachedFile={
                                                        entry.attachedFile
                                                    }
                                                />
                                                <ChatUserBubbleOption 
                                                    body={entry.message}
                                                />
                                            </div>
                                        </div>
                                    ) : (
                                        <div
                                            className="chat-converation-ai"
                                            key={`ai-${index}`}
                                        >
                                            <ChatAskPolarisAvatar />
                                            <ChatAskPolarisBubble
                                                title=""
                                                body={entry.message}
                                                isStreaming={index === streamingIndex}
                                            />
                                            <ChatAskpolarisBubbleOption 
                                                body={entry.message}
                                            />
                                        </div>
                                    )
                                )}

                                {/* Bottom anchor to keep track of scrollability */}
                                <div ref={bottomRef} />
                            </>
                        )}
                    </div>
                </div>

                {/* Chat User Input */}
                <div className="chat-interactions blur-200">
                    <div className="chat-chatbox">
                        <div className="chat-chatbox-input-wrapper">
                            {/* File Attachment Display */}
                            {selectedFile && (
                                <div className="chat-selected-file">
                                    <div className="file-info">
                                        <span className="material-symbols-outlined">
                                            description
                                        </span>
                                        <span className="file-name">
                                            {selectedFile.name}
                                        </span>
                                    </div>

                                    <div className="file-material-close-upload">
                                        <ADSIconButton>
                                            <span
                                                className="material-symbols-outlined"
                                                onClick={removeSelectedFile}
                                            >
                                                close
                                            </span>
                                        </ADSIconButton>
                                    </div>
                                </div>
                            )}

                            {/* Chat Input */}
                            <div className="chat-chatbox-input-container">
                                <textarea                  
                                    className="chat-chatbox-input-field"
                                    placeholder="Ask me anything..."
                                    value={inputValue}
                                    onChange={(e) =>
                                        setInputValue(e.target.value)
                                    }
                                    onKeyDown={(e) => {
                                        if (e.key === 'Enter') {
                                            e.preventDefault();
                                            if ((inputValue.trim() === '' && !selectedFile) || streamingIndex !== null || isSendingMessage) return;
                                            handleSend();
                                        }
                                    }}
                                />

                                <div
                                    className={`chat-chatbox-input-container-button ${
                                        (inputValue.trim() === '' && !selectedFile) || streamingIndex !== null || isSendingMessage
                                            ? 'chat-send-button-disabled'
                                            : ''
                                    }`}
                                    onClick={() => {
                                        if ((inputValue.trim() === '' && !selectedFile) || streamingIndex !== null || isSendingMessage) return;
                                        handleSend();
                                    }}
                                >
                                    <ADSIconButton>
                                        <span className="material-symbols-outlined material-chat-arrow-upward">
                                            arrow_upward
                                        </span>
                                    </ADSIconButton>
                                </div>
                            </div>
                        </div>

                        {/* Secondary Action Buttons */}
                        <div className="chat-chatbox-secondary-actions">                                   
                            {showUploadModal && (
                                <div className="chat-chatbox-secondary-actions-fileupload elevation-200">
                                    <p className="headline-small">
                                        Upload File
                                    </p>
                                    
                                    <div className="modal-upload-file-browse-container">
                                        <label className="modal-upload-file-browse-button">
                                            <p className="modal-upload-file-browse-button-text">
                                                Browse File
                                            </p>
                                            <input
                                                type="file"
                                                onChange= {handleFileSelect}
                                            />
                                        </label>

                                        {selectedFile && (
                                            <div className="filename-display">
                                                <p>{selectedFile?.name}</p>
                                                
                                                <button
                                                    className="remove-btn"
                                                    onClick={() =>
                                                        setSelectedFile(null)
                                                    }
                                                >
                                                    <span className="material-symbols-outlined">cancel</span>
                                                </button>  
                                            </div>
                                        )}
                                    </div>

                                    <div className="modal-upload-file-actions">
                                        <button
                                            disabled={
                                                !selectedFile || uploading
                                            }  
                                            className="upload-btn"
                                            onClick={handleFileUpload}
                                        >
                                            {uploading
                                                ? 'Uploading...'
                                                : uploaded
                                                    ? 'File successfully uploaded!'
                                                    : 'Upload File'}
                                        </button>

                                        <button
                                            className="cancel-btn"
                                            onClick={cancelUploadModal}
                                        >
                                            {uploaded ? 'Close' : 'Cancel'}
                                        </button>
                                    </div>

                                </div>
                            )}

                            <div onClick={() => openUploadModal()}>
                                <ADSButton>
                                    <span
                                        className="material-symbols-outlined"
                                    >
                                        attach_file_add
                                    </span>
                                </ADSButton>
                            </div>

                            {showRecomendationModal && (
                                <div className="chat-chatbox-secondary-actions-recommendation elevation-200">
                                   <button onClick={() => {handleSelectionSkill('Personalized')}}><p>Personalized</p></button>
                                   <button onClick={() => {handleSelectionSkill('Beginner')}}><p>Beginner</p></button>
                                   <button onClick={() => {handleSelectionSkill('Intermediate')}}><p>Intermediate</p></button>
                                   <button className="chat-chatbox-secondary-actions-recommendation-button-last" onClick={() => {handleSelectionSkill('Advanced')}}><p>Advanced</p></button>
                                </div>
                            )}
                                
                            <div onClick={() => toggleRecomendationModal()}>
                                <ADSButton>
                                    <span
                                        className="material-symbols-outlined"
                                    >
                                        sort
                                    </span>
                                </ADSButton>
                            </div>

                        
                        </div>
                    </div>
                </div>
            </div>
        </>
    );
}

export default Chat;
