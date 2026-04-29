import { useEffect, useCallback } from 'react';

interface UseScrollToTopProps {
    onScrollToTop: () => void;
    isLoading: boolean;
    hasMore: boolean;
    threshold?: number;
}

export const useScrollToTop = ({
    onScrollToTop,
    isLoading,
    hasMore,
    threshold = 100,
}: UseScrollToTopProps) => {
    const handleScroll = useCallback(
        (event: Event) => {
            const target = event.target as HTMLElement;

            if (!target || isLoading || !hasMore) return;

            // Check if user scrolled near the top
            if (target.scrollTop <= threshold) {
                onScrollToTop();
            }
        },
        [onScrollToTop, isLoading, hasMore, threshold]
    );

    useEffect(() => {
        const scrollContainer = document.querySelector('.chat-conversation');

        if (scrollContainer) {
            scrollContainer.addEventListener('scroll', handleScroll);

            return () => {
                scrollContainer.removeEventListener('scroll', handleScroll);
            };
        }
    }, [handleScroll]);
};
