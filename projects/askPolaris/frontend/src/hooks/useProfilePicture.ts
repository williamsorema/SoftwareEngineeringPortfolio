import { useState, useEffect, useCallback, useRef } from 'react';

interface UseProfilePictureOptions {
    userId: string;
    profilePictureUrl: string | null | undefined;
    refreshInterval?: number; // in minutes, default 23 hours
}

export const useProfilePicture = ({
    userId,
    profilePictureUrl,
    refreshInterval = 360, // 6 hours (backend caches for 23 hours, so we can be more relaxed)
}: UseProfilePictureOptions) => {
    const [profileImageUrl, setProfileImageUrl] = useState<string | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(false);
    const refreshIntervalRef = useRef<NodeJS.Timeout | null>(null);

    const fetchProfilePictureUrl = useCallback(async () => {
        if (!userId || !profilePictureUrl) {
            setProfileImageUrl(null);
            return;
        }

        setLoading(true);
        setError(false);

        try {
            const response = await fetch(
                `/api/profile-picture/get-picture-url?user_id=${userId}`
            );

            if (!response.ok) {
                console.warn(
                    'Profile picture service unavailable, using initials'
                );
                setProfileImageUrl(null);
                setError(true);
                return;
            }

            const data = await response.json();

            if (data?.url) {
                // Preload the image to prevent flash of broken icon
                const img = new Image();
                img.onload = () => {
                    setProfileImageUrl(data.url);
                    setError(false);
                };
                img.onerror = () => {
                    console.warn(
                        'Profile picture failed to load, using initials'
                    );
                    setProfileImageUrl(null);
                    setError(true);
                };
                img.src = data.url;
            } else {
                setProfileImageUrl(null);
                setError(true);
            }
        } catch (err) {
            console.warn(
                'Profile picture fetch failed:',
                err,
                'using initials'
            );
            setProfileImageUrl(null);
            setError(true);
        } finally {
            setLoading(false);
        }
    }, [userId, profilePictureUrl]);

    // Set up automatic refresh
    useEffect(() => {
        // Clear any existing interval
        if (refreshIntervalRef.current) {
            clearInterval(refreshIntervalRef.current);
        }

        if (userId && profilePictureUrl) {
            // Initial fetch
            fetchProfilePictureUrl();

            // Set up automatic refresh (backend handles caching, so this is just for safety)
            refreshIntervalRef.current = setInterval(
                () => {
                    console.log('Frontend refresh check for user:', userId);
                    fetchProfilePictureUrl();
                },
                refreshInterval * 60 * 1000
            ); // Convert minutes to milliseconds
        }

        return () => {
            if (refreshIntervalRef.current) {
                clearInterval(refreshIntervalRef.current);
            }
        };
    }, [userId, profilePictureUrl, refreshInterval, fetchProfilePictureUrl]);

    // Manual refresh function
    const refreshUrl = useCallback(() => {
        fetchProfilePictureUrl();
    }, [fetchProfilePictureUrl]);

    return {
        profileImageUrl,
        loading,
        error,
        refreshUrl,
    };
};
