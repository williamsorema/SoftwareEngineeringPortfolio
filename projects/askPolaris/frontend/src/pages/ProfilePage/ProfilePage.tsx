import './ProfilePage.css';
import { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useNavigate } from 'react-router-dom';

/* Components */
import MyInfo from './components/MyInfo/MyInfo';
import MyDevices from './components/MyDevices/MyDevices';
import SelfAssessment from './components/SelfAssessment/SelfAssessment';
import Navbar from '../ChatPage/components/Navbar/Navbar';
import NavRail from '../ChatPage/components/Navrail/Navrail';
import Tabs from '../../components/common/Tabs/Tabs';
import UploadPhotoModal from '../../components/modals/UploadPhotoModal/UploadPhotoModal';

function ProfilePage() {
    const [activeTab, setActiveTab] = useState(0);
    const { user, login, logout } = useAuth();  // Inside the component!
    const navigate = useNavigate();
    const [profileImageUrl, setProfileImageUrl] = useState<string | null>(null);
    const [showUploadModal, setShowUploadModal] = useState(false);

    const handleLogout = () => {
        logout(); // Clear auth state
        navigate('/'); // Redirect to landing page
    };

    const handleEditPhotoClick = () => {
        setShowUploadModal(true);
    };

    const handleModalClose = () => {
        setShowUploadModal(false);
    };

    const handlePhotoUpload = async (blob: Blob) => {
        if (!user?.UserID) {
            console.error('User ID is missing.');
            return;
        }

        const formData = new FormData();
        formData.append('user_id', user.UserID);
        formData.append('image', blob, 'profile.png');

        try {
            const response = await fetch('/api/profile-picture/upload', {
                method: 'POST',
                body: formData,
            });

            if (response.ok) {
                const result = await response.json();
                if (result.profile_picture_url && user) {
                    const updatedUser = {
                        ...user,
                        Profile_Picture_URL: result.profile_picture_url,
                    };
                    login(updatedUser);
                }
                setShowUploadModal(false);
            } else {
                const errorData = await response.json();
                console.error('Failed to upload photo:', errorData.message);
            }
        } catch (error) {
            console.error('Error uploading photo:', error);
        }
    };

    useEffect(() => {
        if (user?.UserID && user.Profile_Picture_URL) {
            fetch(`/api/profile-picture/get-picture-url?user_id=${user.UserID}`)
                .then((response) => response.json())
                .then((data) => {
                    if (data.url) {
                        setProfileImageUrl(data.url);
                    }
                })
                .catch(() => setProfileImageUrl(null));
        } else {
            setProfileImageUrl(null);
        }
    }, [user?.UserID, user?.Profile_Picture_URL]);

    const tabOptions = [
        { label: 'My Info' },
        { label: 'My Devices' },
        { label: 'Self-Assessment' },
    ];

    if (!user) {
        return (
            <main id="profile">
                <div className="mip-app-left">
                    <NavRail />
                </div>
                <div className="mip-app-right">
                    <div>Loading profile...</div>
                </div>
            </main>
        );
    }

    return (
        <main id="profile">
            <div className="mip-app-left">
                <NavRail />
            </div>

            <div className="mip-app-right">
                <Navbar />

                <div className="mip-profile-page"> 
                    <div className="mip-profile-page-main-content">
                        <div className="mip-profile-container">
                            <div className="mip-profile-header">
                                <div className="mip-profile-header-user-info">
                                    <div className="mip-profile-avatar-container">
                                        <img
                                            src={profileImageUrl || ''}
                                            alt="User Avatar"
                                            className="mip-profile-avatar"
                                        />
                                        <button
                                            className="mip-profile-avatar-edit"
                                            onClick={handleEditPhotoClick}
                                        >
                                            <span className="material-symbols-outlined">
                                                edit_square
                                            </span>
                                        </button>
                                    </div>
                                    <div className="mip-user-details">
                                        <h1 className="mip-profile-name">
                                            {user.Rank_Grade} {user.Name}
                                        </h1>
                                        <p className="mip-profile-email">{user.Email}</p>
                                    </div>
                                </div>
                                
                                {/* Log Out Button */}
                                <button className="mip-profile-logout"
                                    onClick={handleLogout}
                                >
                                    Log Out
                                </button>
                            </div>

                            <div className="mip-profile-body">
                                <div className="mip-header-container">
                                    <div className="mip-header-name">
                                        <span className="material-symbols-outlined">
                                            id_card
                                        </span>
                                        <h2 className="headline-large">My Profile</h2>
                                    </div>
                                    <div className="mip-tabs-container">
                                        <Tabs
                                            tabs={tabOptions}
                                            activeTab={activeTab}
                                            onTabChange={setActiveTab}
                                        />
                                    </div>
                                </div>
                                <div className="mip-profile-tab-content">
                                    {activeTab === 0 && (
                                        <MyInfo
                                            onProfileUpdate={() => {
                                                /* not needed anymore */
                                            }}
                                        />
                                    )}
                                    {activeTab === 1 && <MyDevices />}
                                    {activeTab === 2 && <SelfAssessment />}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                {showUploadModal && (
                    <UploadPhotoModal
                        onClose={handleModalClose}
                        onUpload={handlePhotoUpload}
                    />
                )}
            </div>
        </main>
    );
}

export default ProfilePage;