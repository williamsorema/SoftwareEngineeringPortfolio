import './ChatUserAvatar.css';
import { useAuth } from '../../../../../../../context/AuthContext';
import { useState, useEffect } from 'react';
import { useProfilePicture } from '../../../../../../../hooks/useProfilePicture';

function ChatUserAvatar() {
    const { user } = useAuth();
    const [initials, setInitials] = useState<string>('');

    // Use the profile picture hook with automatic refresh
    const { profileImageUrl } = useProfilePicture({
        userId: user?.UserID || '',
        profilePictureUrl: user?.Profile_Picture_URL,
    });

    useEffect(() => {
        if (user?.Name) {
            const nameParts = user.Name.split(' ');
            const firstName = nameParts[0];
            const lastName =
                nameParts.length > 1 ? nameParts[nameParts.length - 1] : '';
            setInitials(
                `${firstName?.[0] ?? ''}${lastName?.[0] ?? ''}`.toUpperCase()
            );
        }
    }, [user?.Name]);

    const userName = user ? `${user.Rank_Grade} ${user.Name}` : 'User';

    return (
        <div className="chat-user-avatar">
            <button className="chat-user-avatar-button" disabled>
                {profileImageUrl ? (
                    <img
                        src={profileImageUrl}
                        alt="User Avatar"
                        className="chat-user-avatar-image"
                    />
                ) : (
                    <div className="chat-user-avatar-initials">
                        {initials || '??'}
                    </div>
                )}
            </button>
            <p className="chat-user-avatar-text title-small">{userName}</p>
        </div>
    );
}

export default ChatUserAvatar;
