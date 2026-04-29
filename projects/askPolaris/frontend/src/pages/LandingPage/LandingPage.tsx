import './LandingPage.css';
import { useNavigate } from 'react-router-dom';
import { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { ADSChip, Divider } from '@sscatlas/atlas-design-system-react';

import backgroundVideo from '../../assets/pages/landing/background/space-field-bg.mp4';
import polarisLogo from '../../assets/Icons/askpolaris-logo.svg';
import polarisMascot from '../../assets/Icons/askpolaris-mascot.svg';
import ussfLogo from '../../assets/pages/landing/images/ussf-logo.svg';

export default function Landing() {
    const navigate = useNavigate();
    const [name, setName] = useState('');
    const [email, setEmail] = useState('');
    const [error, setError] = useState(''); // Inline error state
    const { login } = useAuth();

    const handleCreateAccount = () => {
        navigate('/register');
    };

    const handleSignIn = async () => {
        if (!name || !email) {
            setError('Please enter both name and email.');
            return;
        }

        try {
            const response = await fetch('http://localhost:5001/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ Email: email, Name: name }),
            });

            const data = await response.json();

            if (data.success) {
                console.log(data);
                console.log('Login successful:', data.user);
                login(data.user);

                // Clear chat state from localStorage to ensure a fresh session
                localStorage.removeItem('chatSessionId');
                localStorage.removeItem('chatMessage');
                localStorage.removeItem('currentStep');
                localStorage.removeItem('isPendingSession');
                localStorage.removeItem('isChatStarted');

                navigate('/chat');
            } else {
                setError('Login failed: Invalid Name or Email'); // Use inline error
            }
        } catch (error) {
            console.error('Login error:', error);
            setError('Server error. Please try again later.');
        }
    };

    return (
        <div id="landing" className="elevation-400">
            <video
                src={backgroundVideo}
                className="landing-background"
                autoPlay
                muted
                loop
                playsInline
            />

            <div className="landing-container">
                <div className="landing-container__card blur-200">
                    <div className="landing-container__card-left">
                        <div className="landing-container__card-left-title-wrapper">
                            <img
                                className="landing-container__card-left-title-wrapper-title"
                                src={polarisLogo}
                                alt="AskPolaris Logo"
                            />
                            <p className="landing-container__card-left-title-wrapper-body title-small">
                                IT HUB
                            </p>
                        </div>

                        <div className="landing-container__card-left-logo-wrapper">
                            <img
                                className="landing-container__card-left-logo-wrapper-mascot"
                                src={polarisMascot}
                                alt="AskPolaris Logo"
                            />
                        </div>

                        <div className="landing-container__card-left-content-wrapper">
                            <p className="landing-container__card-left-content-wrapper-title headline-larg">
                                Hello! I’m Polaris. Your AI personal IT assistant.
                            </p>
                            <p className="landing-container__card-left-content-wrapper-body body-larg">
                                I can help you troubleshoot issues, answer technical questions,
                                and learn IT topics, all personalized to your skill level. I
                                also keep you updated with the latest IT news, announcements,
                                and resources streamlining support and communication in one
                                smart platform.
                            </p>

                            <div
                                className="landing-container__card-left-content-wrapper-button--learn"
                                onClick={handleSignIn}
                            >
                                <ADSChip>
                                    <span className="material-symbols-outlined">info</span>
                                    Learn more
                                </ADSChip>
                            </div>
                        </div>
                    </div>

                    <div className="landing-container__card-right">
                        <p className="landing-container__card-right-title headline-small">
                            Login to your account
                        </p>

                        <input
                            className="landing-container__card-right-input--username"
                            type="text"
                            placeholder="Full Name"
                            value={name}
                            onChange={(e) => setName(e.target.value)}
                            onKeyDown={(e) => {
                                if (e.key === 'Enter') {
                                    e.preventDefault();
                                    handleSignIn();
                                }
                            }}
                        />

                        <input
                            className="landing-container__card-right-input--email"
                            type="text"
                            placeholder="Email Address"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            onKeyDown={(e) => {
                                if (e.key === 'Enter') {
                                    e.preventDefault(); 
                                    handleSignIn();
                                }
                            }}
                        />

                        {error && (
                            <p
                                style={{
                                    color: 'red',
                                    marginTop: '8px',
                                    fontWeight: '500',
                                    textAlign: 'center',
                                    width: '100%',
                                }}
                            >
                                {error}
                            </p>
                        )}

                        <div
                            className="landing-container__card-right-button--signin"
                            onClick={handleSignIn}
                        >
                            <ADSChip>Sign In</ADSChip>
                        </div>

                        <p className="landing-container__card-right-divider">
                            <Divider></Divider> OR <Divider></Divider>
                        </p>

                        <p className="landing-container__card-right-body body-mediu">
                            Already have an account?
                        </p>

                        <div
                            className="landing-container__card-right-button--create"
                            onClick={handleCreateAccount}
                        >
                            <ADSChip>Create Account</ADSChip>
                        </div>
                    </div>
                </div>

                <div className="landing-container__org">
                    <img
                        src={ussfLogo}
                        className="landing-container__org-logo"
                        alt="USSF Logo"
                    />
                    <p className="landing-container__org-title body-small">
                        US Space Force • Space Systems Command
                    </p>
                </div>
            </div>
        </div>
    );
}
