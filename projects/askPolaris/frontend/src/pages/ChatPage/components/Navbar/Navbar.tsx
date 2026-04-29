import './Navbar.css';
import { Link } from 'react-router-dom';
import { useAuth } from '../../../../context/AuthContext';
import PagesURL from '../../../../router/routes';
import { useState, useEffect } from 'react';
import { useProfilePicture } from '../../../../hooks/useProfilePicture';

import askPolaris from '../../../../assets/Icons/askpolaris-logo-black.svg';

function Navbar() {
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
            setInitials(`${firstName?.[0] ?? ''}${lastName?.[0] ?? ''}`);
        }
    }, [user?.Name]);

    return (
        <div className="navbar blur-200">
            <img
                src={askPolaris}
                className="navbar-askpolaris"
                alt="AskPolaris Wordmark"
            />
            {user && (
                <Link to={PagesURL.profile} className="navbar-user-avatar">
                    {profileImageUrl ? (
                        <img
                            src={profileImageUrl}
                            className="navbar-user-avatar-image"
                            alt="User Avatar"
                        />
                    ) : (
                        <div className="navbar-user-avatar-initials">
                            {initials || '??'}
                        </div>
                    )}
                </Link>
            )}
        </div>
    );
}

export default Navbar;
