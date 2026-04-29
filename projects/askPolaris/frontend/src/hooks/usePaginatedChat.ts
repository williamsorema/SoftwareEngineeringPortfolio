import { useState, useCallback, useRef } from 'react';
import { getChatSessionPaginated } from '../api/chat';

interface ChatMessage {
    UserMessage: string;
    BotResponse: string;
    // Add other message properties as needed
}

interface UsePaginatedChatReturn {
    messages: ChatMessage[];
    loading: boolean;
    hasMore: boolean;
    totalCount: number;
    loadInitialMessages: (sessionId: string) => Promise<void>;
    loadMoreMessages: () => Promise<void>;
    reset: () => void;
    isLoadingMore: boolean;
}

export const usePaginatedChat = (
    initialLimit: number = 20
): UsePaginatedChatReturn => {
    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [loading, setLoading] = useState(false);
    const [isLoadingMore, setIsLoadingMore] = useState(false);
    const [hasMore, setHasMore] = useState(true);
    const [totalCount, setTotalCount] = useState(0);
    const [currentPage, setCurrentPage] = useState(0);
    const currentSessionId = useRef<string | null>(null);

    const loadInitialMessages = useCallback(
        async (sessionId: string) => {
            if (!sessionId) return;

            setLoading(true);
            currentSessionId.current = sessionId;

            try {
                const result = await getChatSessionPaginated(
                    sessionId,
                    0,
                    initialLimit
                );

                if (result) {
                    // For chat, we want newest messages first, so reverse the order
                    // The backend should return messages in chronological order
                    setMessages(result.messages.reverse());
                    setHasMore(result.hasMore);
                    setTotalCount(result.totalCount);
                    setCurrentPage(0);
                } else {
                    setMessages([]);
                    setHasMore(false);
                    setTotalCount(0);
                }
            } catch (error) {
                console.error('Error loading initial messages:', error);
                setMessages([]);
                setHasMore(false);
            } finally {
                setLoading(false);
            }
        },
        [initialLimit]
    );

    const loadMoreMessages = useCallback(async () => {
        if (!currentSessionId.current || isLoadingMore || !hasMore) return;

        setIsLoadingMore(true);

        try {
            const nextPage = currentPage + 1;
            const result = await getChatSessionPaginated(
                currentSessionId.current,
                nextPage,
                initialLimit
            );

            if (result && result.messages.length > 0) {
                // Prepend older messages to the beginning of the array
                setMessages((prev) => [...result.messages.reverse(), ...prev]);
                setHasMore(result.hasMore);
                setCurrentPage(nextPage);
            } else {
                setHasMore(false);
            }
        } catch (error) {
            console.error('Error loading more messages:', error);
            setHasMore(false);
        } finally {
            setIsLoadingMore(false);
        }
    }, [currentPage, hasMore, isLoadingMore, initialLimit]);

    const reset = useCallback(() => {
        setMessages([]);
        setLoading(false);
        setIsLoadingMore(false);
        setHasMore(true);
        setTotalCount(0);
        setCurrentPage(0);
        currentSessionId.current = null;
    }, []);

    return {
        messages,
        loading,
        hasMore,
        totalCount,
        loadInitialMessages,
        loadMoreMessages,
        reset,
        isLoadingMore,
    };
};
