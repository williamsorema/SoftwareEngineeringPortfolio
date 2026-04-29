import './ProfileCreationConfirmation.css';
import { useNavigate } from 'react-router-dom';
import { useOnboarding } from '../../context/OnboardingContext';

import { ADSChip } from '@sscatlas/atlas-design-system-react';

import backgroundVideo from '../../assets/pages/landing/background/space-field-bg.mp4';
import polarisLogo from '../../assets/Icons/askpolaris-logo.svg';
import polarisMascot from '../../assets/Icons/askpolaris-mascot.svg';

export default function ProfileCreationConfirmation() {
    const navigate = useNavigate();
    const { onboardingData } = useOnboarding();

    const {
        profileImage,
        rankGrade,
        firstName,
        lastName,
        jobTitle,
        organization,
        dutyLocation,
    } = onboardingData;

    const fullName = `${firstName || ''} ${lastName || ''}`.trim();
    const displayName = rankGrade ? `${rankGrade} ${fullName}` : fullName;

    const handleNext = () => {
        // Clear chat state from localStorage to ensure a fresh session
        localStorage.removeItem('chatSessionId');
        localStorage.removeItem('chatMessage');
        localStorage.removeItem('currentStep');
        localStorage.removeItem('isPendingSession');
        localStorage.removeItem('isChatStarted');
        navigate('/chat');
    };

    return (
        <div id="create" className="elevation-400">
            <video
                src={backgroundVideo}
                className="create-background"
                autoPlay
                muted
                loop
                playsInline
            />

            <div className="create-container">
                <p className="create-container__card-left-content-wrapper-title headline-larg">
                    Account Successfully Created
                </p>

                <div className="create-container__card blur-200">
                    <div className="create-container__card-left-title-wrapper">
                        <img
                            className="create-container__card-left-title-wrapper-title"
                            src={polarisLogo}
                            alt="AskPolaris Logo"
                        />
                        <p className="create-container__card-left-title-wrapper-body title-small">
                            IT HUB
                        </p>
                    </div>

                    <div className="create-container__card-left-content-wrapper">
                        <div className="create-container__card-left-logo-wrapper">
                            {profileImage ? (
                                <img
                                    className="create-container__card-left-logo-wrapper-mascot"
                                    src={profileImage}
                                    alt="User Profile"
                                />
                            ) : (
                                <div className="create-container__card-left-logo-wrapper-initials">
                                    {firstName?.[0]}
                                    {lastName?.[0]}
                                </div>
                            )}
                        </div>

                        <div className="">
                            <p className="create-container__card-left-content-wrapper-body">
                                {displayName}
                            </p>
                            <p className="create-container__card-left-content-wrapper-body">
                                {jobTitle || 'Job Title Not Set'}
                            </p>
                            <p className="create-container__card-left-content-wrapper-body">
                                {organization || 'Organization Not Set'}
                            </p>
                            <p className="create-container__card-left-content-wrapper-body">
                                {dutyLocation || 'Location Not Set'}
                            </p>
                        </div>
                    </div>

                    <div
                        className="create-container__card-right-button--create"
                        onClick={handleNext}
                    >
                        <ADSChip>Let's Get Started</ADSChip>
                    </div>
                </div>
            </div>
        </div>
    );
}
